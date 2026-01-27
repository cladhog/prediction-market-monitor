from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="prediction-market-monitor",
    version="0.1.0",
    author="August",
    author_email="august@example.com",
    description="Real-time monitoring and alerting for prediction market arbitrage",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/cladhog/prediction-market-monitor",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Office/Business :: Financial",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "click>=8.0.0",
        "aiohttp>=3.8.0",
        "rich>=13.0.0",
    ],
    entry_points={
        "console_scripts": [
            "pm-monitor=prediction_market_monitor.cli:main",
        ],
    },
    include_package_data=True,
)
