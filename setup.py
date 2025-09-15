"""
Advanced setup configuration for AI Mentor Pro with enhanced features.
"""

import ast
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

from setuptools import find_packages, setup

# Version extraction from __init__.py
HERE = Path(__file__).parent
SRC = HERE / "src"

def get_version() -> str:
    """Extract version from __init__.py without importing it."""
    version_file = SRC / "ai_mentor" / "__init__.py"
    version_match = re.search(
        r'^__version__\s*=\s*["\']([^\"\']+)[\"\']',
        version_file.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if version_match:
        return version_match.group(1)
    raise RuntimeError("Unable to find version string in __init__.py")

def parse_requirements_file(filename: str) -> List[str]:
    """Parse requirements file and return list of requirements."""
    requirements = []
    with open(HERE / filename, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                # Handle -r requirements.txt
                if line.startswith("-r"):
                    req_file = line.split(" ")[1]
                    requirements.extend(parse_requirements_file(req_file))
                else:
                    requirements.append(line)
    return requirements

class SetupConfig:
    """Advanced setup configuration with validation and environment support."""
    
    def __init__(self):
        self.name = "ai-mentor-pro"
        self.version = get_version()
        self.description = (
            "An advanced AI assistant for developers with file management "
            "and code quality features"
        )
        self.long_description = (HERE / "README.md").read_text(encoding="utf-8")
        self.author = "AI Mentor Team"
        self.author_email = "contact@aimentor.dev"
        self.url = "https://github.com/yourusername/ai-mentor-pro"
        self.python_requires = ">=3.8"
        self.classifiers = [
            "Development Status :: 4 - Beta",
            "Intended Audience :: Developers",
            "License :: OSI Approved :: MIT License",
            "Programming Language :: Python :: 3",
            "Programming Language :: Python :: 3.8",
            "Programming Language :: Python :: 3.9",
            "Programming Language :: Python :: 3.10",
            "Programming Language :: Python :: 3.11",
            "Operating System :: OS Independent",
            "Topic :: Software Development",
            "Topic :: Software Development :: Libraries :: Application Frameworks",
            "Topic :: Software Development :: Libraries :: Python Modules",
            "Topic :: Utilities",
        ]
        self.keywords = [
            "ai", "mentor", "developer", "assistant", "code", "productivity",
            "llm", "ollama", "automation", "code-quality"
        ]
        self.project_urls = {
            "Bug Reports": f"{self.url}/issues",
            "Source": self.url,
            "Documentation": f"{self.url}/blob/main/README.md",
        }
        
    def get_install_requires(self) -> List[str]:
        """Get install requirements with environment-specific extras."""
        requirements = parse_requirements_file("requirements.txt")
        
        # Add platform-specific dependencies
        if sys.platform == "win32":
            requirements.append("pywin32>=300")
            
        return requirements
        
    def get_extras_require(self) -> Dict[str, List[str]]:
        """Get optional dependencies for different use cases."""
        return {
            "dev": [
                "pytest>=7.0",
                "pytest-cov>=4.0",
                "mypy>=1.0",
                "black>=23.0",
                "isort>=5.0",
                "flake8>=6.0",
            ],
            "gpu": [
                "torch>=2.0.0",
                "torchvision",
                "torchaudio",
            ],
            "docs": [
                "sphinx>=6.0",
                "sphinx-rtd-theme>=1.0",
                "myst-parser>=1.0",
            ],
        }

def main():
    """Main setup function with advanced configuration."""
    config = SetupConfig()
    
    setup(
        name=config.name,
        version=config.version,
        description=config.description,
        long_description=config.long_description,
        long_description_content_type="text/markdown",
        author=config.author,
        author_email=config.author_email,
        url=config.url,
        packages=find_packages(where="src"),
        package_dir={"": "src"},
        package_data={
            "ai_mentor": ["py.typed", "*.json", "*.yaml"],
        },
        include_package_data=True,
        install_requires=config.get_install_requires(),
        extras_require=config.get_extras_require(),
        python_requires=config.python_requires,
        entry_points={
            "console_scripts": [
                "ai-mentor=ai_mentor.__main__:app",
                "ai-mentor-master=ai_mentor.cli.master:main",
            ],
        },
        classifiers=config.classifiers,
        keywords=config.keywords,
        project_urls=config.project_urls,
        # Advanced metadata
        zip_safe=False,
        license="MIT",
        platforms=["any"],
    )

if __name__ == "__main__":
    main()
