from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from rich import print
import time
from typing import Callable


_scheduler: BackgroundScheduler | None = None
_job_callback: Callable[[], None] | None = None


def _job_wrapper():
    try:
        if _job_callback is not None:
            _job_callback()
        else:
            print("[red]No job callback configured for scheduler")
    except Exception as e:
        print(f"[red]Scheduled ingest failed: {e}")


def start_scheduler(minutes: int = 60, job_callback: Callable[[], None] | None = None):
    global _scheduler, _job_callback
    if _scheduler is not None and _scheduler.running:
        print("[yellow]Scheduler already running")
        return
    _job_callback = job_callback
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(_job_wrapper, IntervalTrigger(minutes=minutes), id="ingest-job", replace_existing=True)
    _scheduler.start()
    print(f"[green]Scheduler started. Running ingest every {minutes} minutes. Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        _scheduler.shutdown()
        print("[yellow]Scheduler stopped")
