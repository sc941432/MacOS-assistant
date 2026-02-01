"""LLM service layer for MacDoctor"""

import json
import re
from typing import Dict, List, Optional
from openai import OpenAI
from macdoctor.core.config import Config
from macdoctor.core.models import Component, Incident, Diagnosis, RiskLevel


class LLMService:
    """Service for LLM interactions"""
    
    def __init__(self):
        Config.validate()
        self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.model = Config.OPENAI_MODEL
    
    def diagnose(
        self, incident: Incident, compressed_evidence: Dict
    ) -> Diagnosis:
        """Get diagnosis from LLM"""
        prompt = self._build_prompt(incident, compressed_evidence)
        
        # Try with JSON response format first (for supported models)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a macOS troubleshooting assistant. Always respond with valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
        except Exception:
            # Fallback for models that don't support response_format
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a macOS troubleshooting assistant. Always respond with valid JSON only, no markdown formatting."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3
            )
        
        content = response.choices[0].message.content
        return self._parse_diagnosis(content)
    
    def _build_prompt(
        self, incident: Incident, compressed_evidence: Dict
    ) -> str:
        """Build diagnosis prompt"""
        # Build history summary
        history_summary = self._summarize_history(incident)
        
        # Build evidence summary - STATUS FIRST (most important)
        status_text = "\n".join([
            f"{key}:\n{value}\n"
            for key, value in compressed_evidence.get("status_snapshots", {}).items()
        ])
        
        # Then patterns and logs
        patterns_text = "\n".join([
            f"  - {p['canonical']} (count: {p['count']})"
            for p in compressed_evidence.get("patterns", [])[:20]
        ])
        
        sample_lines = "\n".join(
            compressed_evidence.get("sample_lines", [])[:50]
        )
        
        prompt = f"""You are a macOS troubleshooting assistant.

CRITICAL ANALYSIS ORDER - READ STATUS SNAPSHOTS FIRST:

STEP 1: Check the status snapshots section FIRST (this is the ground truth):
- For BLUETOOTH: Look at bluetooth_profiler - Is Bluetooth ON? Are any devices Connected?
  * If Bluetooth is ON and devices show as "Connected" with battery levels, the system is WORKING
  * If devices show as "Not Connected" but Bluetooth is ON, this is NORMAL if devices are simply turned off or out of range
  * Check bluetoothd_status: Is the daemon running? (If yes, that's good)
- For WIFI: Look at wifi_airport and wifi_summary - Is WiFi connected? What's the SSID and signal strength?
  * If SSID is shown and RSSI is reasonable (e.g., -30 to -70), WiFi is WORKING
  * If no SSID or "off" state, check if WiFi is supposed to be on
  * Check wifid_status: Is the WiFi daemon running?
- For NETWORK: Check network_interfaces, DNS, and network_preferences
  * Look for active interfaces (en0, en1, etc.) with IP addresses
  * Check DNS configuration is present
- For PROCESS/APP: Check process_status - Is the process running? What's its state?
  * Check app_bundle_id and app_version if available
  * Check crash_logs - Are there recent crashes?
  * Check application_logs - Any errors or warnings?
  * Check memory_usage - Is it using excessive resources?
- For SYSTEM: Check system_load and memory - Are resources normal?

STEP 2: Only AFTER checking status, look at logs:
- Many "errors" in logs are actually normal operational messages
- "Error getting Application State" is often just a warning, not a failure
- "XPC connection error" during daemon restart is normal
- Focus on patterns that indicate actual failures, not routine operational messages

STEP 3: Determine if there's actually a problem (apply logic based on component):
- BLUETOOTH: If status shows ON + Device Connected + Daemon Running = NO PROBLEM (even if logs have warnings)
- WIFI: If status shows Connected + SSID present + Good signal = NO PROBLEM (even if logs have warnings)
- NETWORK: If interfaces show IP addresses + DNS configured = NO PROBLEM
- PROCESS/APP: If process is running + No recent crashes + Normal resource usage = NO PROBLEM
  * If app crashed recently, that's a problem
  * If app is using excessive memory/CPU, that might be a problem
  * If app won't start, that's definitely a problem
- SYSTEM: If load is normal and memory available = NO PROBLEM
- Only flag as problem if: Component OFF when should be ON, or connections keep dropping, or daemons crashed, or user explicitly reports an issue

Incident context:
- Incident ID: {incident.id}
- Component: {incident.component.value}
- Symptom: {incident.symptom or "Not specified - user may not have described a specific issue"}
- Status: {incident.status.value}

Previous history:
{history_summary}

Current evidence:

STATUS SNAPSHOTS (CHECK THIS FIRST - THIS IS THE ACTUAL SYSTEM STATE):
{status_text}

Log Patterns (counted) - Many of these may be normal operational messages:
{patterns_text}

Representative log lines - Review these AFTER checking status above:
{sample_lines}

Task:
1) FIRST: Determine if there is actually a problem or if this is normal operation
   - If no real problem exists, state that clearly in the summary
   - If the user's symptom doesn't match the evidence, explain the discrepancy
2) If there IS a problem: Provide a short diagnosis summary (2-3 sentences)
3) List probable causes ranked by likelihood (or "No issues detected" if normal)
4) Suggest a fix plan with low-risk steps first (or "No action needed" if normal)
5) Return ONLY valid JSON with these exact keys:
   - summary (string) - MUST indicate if there's actually a problem or if this is normal
   - confidence (float 0.0-1.0)
   - probable_causes (array of strings) - can be ["No issues detected"] if normal
   - commands (array of objects, each with: id, label, command, needs_sudo, danger_level, expected_effect)
     - If no problem: commands array can be empty []
   - manual_steps (array of strings)
   - rollback_notes (string, optional)

Important:
- danger_level must be one of: "low", "medium", "high"
- Commands should be safe and reversible when possible
- Start with low-risk actions (restart services, toggle interfaces)
- Never suggest destructive commands without clear warnings
- If status shows normal operation (e.g., Bluetooth is on but no devices connected because none are turned on), 
  clearly state this is NOT a problem and explain what normal operation looks like
"""
        return prompt
    
    def _summarize_history(self, incident: Incident) -> str:
        """Summarize incident history"""
        if not incident.history:
            return "No previous actions taken."
        
        summary_parts = []
        for entry in incident.history[-5:]:  # Last 5 entries
            if entry.type == "action_execution":
                action_data = entry.data.get("action", {})
                exit_code = entry.data.get("exit_code", "?")
                feedback = entry.data.get("user_feedback", "none")
                summary_parts.append(
                    f"- Ran: {action_data.get('label', 'unknown')} "
                    f"(exit_code={exit_code}, "
                    f"feedback={feedback})"
                )
            elif entry.type == "diagnosis":
                diag_data = entry.data
                summary_parts.append(
                    f"- Previous diagnosis: {diag_data.get('summary', 'N/A')} "
                    f"(confidence={diag_data.get('confidence', 0):.2f})"
                )
        
        return "\n".join(summary_parts) if summary_parts else "No previous actions taken."
    
    def _parse_diagnosis(self, content: str) -> Diagnosis:
        """Parse LLM response into Diagnosis model"""
        # Try to extract JSON if wrapped in markdown
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            content = json_match.group(0)
        
        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse LLM response as JSON: {e}\nContent: {content}")
        
        # Validate and normalize
        if "commands" in data:
            for cmd in data["commands"]:
                # Normalize danger_level
                danger = cmd.get("danger_level", "medium").lower()
                if danger not in ["low", "medium", "high"]:
                    danger = "medium"
                cmd["danger_level"] = danger
        
        return Diagnosis(**data)

