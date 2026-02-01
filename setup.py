from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="macdoctor",
    version="0.1.0",
    description="macOS LLM Troubleshooting Assistant",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="MacDoctor Team",
    author_email="",
    url="https://github.com/yourusername/macdoctor",
    packages=find_packages(),
    install_requires=[
        "openai>=1.0.0",
        "python-dateutil>=2.8.2",
        "pydantic>=2.0.0",
        "rich>=13.0.0",
        "click>=8.0.0",
    ],
    entry_points={
        "console_scripts": [
            "macdoctor=macdoctor.cli:main",
        ],
    },
    python_requires=">=3.9",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "Topic :: System :: Systems Administration",
        "Topic :: Utilities",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: MacOS",
    ],
    keywords="macos troubleshooting llm diagnosis system-admin",
)
