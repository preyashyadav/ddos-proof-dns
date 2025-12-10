import time

from gatekeeper import start_all


if __name__ == "__main__":
    start_all()
    while True:
        time.sleep(3600)
