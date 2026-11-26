from datetime import datetime, timezone
import requests
import sched, time
from sense_hat import SenseHat

sense = SenseHat()

BASE_URL = "https://measurementsapi9000-b4bsbph8awg2gya7.germanywestcentral-01.azurewebsites.net/api/measurements"
measurementInterval: int = 3

def takeMeasurement(scheduler): 
    # schedule the next call first
    scheduler.enter(measurementInterval, 1, takeMeasurement, (scheduler,))
    temp = sense.get_temperature()
    humidity = sense.get_humidity()
    now_utc = datetime.now(timezone.utc)
    json_data = {
        "Temperature": temp,
        "Humidity": humidity,
        "Time": int(now_utc.timestamp()),
    }
    response = requests.post(BASE_URL, json=json_data)
    print(response.status_code, response.text)

my_scheduler = sched.scheduler(time.time, time.sleep)
my_scheduler.enter(measurementInterval, 1, takeMeasurement, (my_scheduler,))
my_scheduler.run()
