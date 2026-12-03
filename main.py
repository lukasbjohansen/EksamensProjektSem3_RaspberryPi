from datetime import datetime, timezone
import getpass
import sched
import time

import requests
from sense_hat import SenseHat

sense = SenseHat()

API_URL = "https://measurementsapi9000-b4bsbph8awg2gya7.germanywestcentral-01.azurewebsites.net/api"
MEASUREMENTS_URL = f"{API_URL}/measurements"
LOGIN_URL = f"{API_URL}/auth/login"

measurementInterval: int = 60
TOKEN_LIFETIME = 2 * 60 * 60   # backend: 2 timer
RENEW_MARGIN = 5 * 60          # forny 5 min før udløb

username = input("Username: ")
password = getpass.getpass("Password: ")

token = None
token_obtained_at = 0.0


def login() -> bool:
    """Henter nyt JWT fra backend. Returnerer True hvis det lykkedes."""
    global token, token_obtained_at
    try:
        response = requests.post(
            LOGIN_URL,
            json={"Username": username, "Password": password},
            timeout=10,
        )
        if response.status_code == 200:
            token = response.json()["token"]
            token_obtained_at = time.time()
            print("Login OK, nyt token hentet")
            return True
        print("Login fejlede:", response.status_code, response.text)
    except requests.RequestException as e:
        print("Login netværksfejl:", e)
    return False


def token_needs_renewal() -> bool:
    if token is None:
        return True
    age = time.time() - token_obtained_at
    return age >= TOKEN_LIFETIME - RENEW_MARGIN


def takeMeasurement(scheduler):
    # planlæg næste kald først
    scheduler.enter(measurementInterval, 1, takeMeasurement, (scheduler,))

    if token_needs_renewal() and not login():
        print("Springer måling over: intet gyldigt token")
        return

    json_data = {
        "Temperature": sense.get_temperature(),
        "Humidity": sense.get_humidity(),
        "Time": int(datetime.now(timezone.utc).timestamp()),
    }

    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.post(
            MEASUREMENTS_URL, json=json_data, headers=headers, timeout=10
        )

        # Tokenet blev afvist (udløbet, serveren genstartet, nøgle ændret osv.)
        if response.status_code == 401:
            print("401 modtaget, logger ind igen og prøver én gang til")
            if login():
                headers = {"Authorization": f"Bearer {token}"}
                response = requests.post(
                    MEASUREMENTS_URL, json=json_data, headers=headers, timeout=10
                )

        print(response.status_code, response.text)
    except requests.RequestException as e:
        print("Netværksfejl:", e)


# Log ind én gang ved start, så forkerte credentials opdages med det samme
if not login():
    raise SystemExit("Kunne ikke logge ind, afslutter.")

my_scheduler = sched.scheduler(time.time, time.sleep)
my_scheduler.enter(measurementInterval, 1, takeMeasurement, (my_scheduler,))
my_scheduler.run()