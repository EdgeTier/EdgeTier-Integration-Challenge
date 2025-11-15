from datetime import datetime, timedelta

import requests
import logging

from threading import Timer
import time
import event_handler

logging.basicConfig(format=event_handler.FORMAT, datefmt="%I:%M:%S %p")
logger = logging.getLogger()
logger.setLevel(logging.INFO)


class LoopTimer(Timer):
    """A repeat timer that overrides the run method of Timer"""
    def run(self):
        while not self.finished.wait(self.interval):
            self.function(*self.args, **self.kwargs)

def process_big_chat_events():
    """ process events from BIG_CHAT_API
        Parameters: No parameters
        Returns: No return values
    """

    logger.info(f"Getting Messages from BigChat")

    # Get events from BigChat.
    parameters = {"start_at": (datetime.now() - timedelta(seconds=1000))}
    events = requests.get(f"{event_handler.BIG_CHAT_API}/events", params=parameters)

    # process the events
    for event in events.json()["events"]:
        if event["event_name"] == "START":
            ev=event_handler.BigChatStart(event)
            ev.process_event()
        elif event["event_name"] == "END":
            ev=event_handler.BigChatEnd(event)
            ev.process_event()
        elif event["event_name"] == "MESSAGE":
            ev=event_handler.BigChatMessage(event)
            ev.process_event()
        elif event["event_name"] == "TRANSFER":
            ev=event_handler.BigChatTransfer(event)
            ev.process_event()
        else:
            logger.info(f"Unknown event type received: {event['event_name']}")

if __name__ == "__main__":
    logger.info(f"Starting")
    # process events from BIG_API every 10 seconds
    timer = LoopTimer(10, process_big_chat_events)
    timer.start()
    # Initial call to process events from BIG_API
    process_big_chat_events()
    # End the Loop after 60 seconds
    time.sleep(60)
    logger.info(f"Ending")
    timer.cancel()
