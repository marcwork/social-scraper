"""Setup script for social-scraper."""

from setuptools import setup, find_packages

setup(
    name="social-scraper",
    version="1.0.0",
    description="Multi-platform social media data scraper & analyzer",
    author="Portfolio Project",
    python_requires=">=3.8",
    packages=find_packages(),
    install_requires=[
        "requests>=2.28.0",
        "pandas>=1.5.0",
    ],
    entry_points={
        "console_scripts": [
            "social-scraper=social_scraper.cli:main",
        ],
    },
)
