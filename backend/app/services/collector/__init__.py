"""Activity collectors: observe the local system and store activity events."""

from app.services.collector.application_monitor import ApplicationMonitor
from app.services.collector.browser_collector import BrowserCollector
from app.services.collector.window_analyzer import WindowAnalyzer

__all__ = ["ApplicationMonitor", "BrowserCollector", "WindowAnalyzer"]
