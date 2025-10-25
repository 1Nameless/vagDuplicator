 #! /bin/env python3

import json, requests, sqlite3, datetime, re, time
from multiprocessing import Pool

con = sqlite3.connect("test.db")
cursor = con.cursor()


def updateStations():
    # load all stations
    url = "https://start.vag.de/dm/api/v1/haltestellen/VGN?name=%25"
    response = requests.get(url).json()

    stations = response['Haltestellen']


    for station in stations:
        name = station["Haltestellenname"]
        vgn_id = station["VGNKennung"]
        latitude = None
        longitude = None
        transport_types = []


        if("Latitude" in station):
            latitude = station["Latitude"]
        else:
            latitude = "NULL"
        if("Longitude" in station):
            longitude = station["Longitude"]
        else:
            longitude = "NULL"
        if("Produkte" in station):
            transport_types = station["Produkte"].split(sep=",")
        else:
            transport_types = []



        sql_string = "INSERT OR REPLACE INTO station (vgn_code, name, latitude, longitude) " + f'VALUES({vgn_id}, "{name}", {latitude}, {longitude});'

        cursor.execute(sql_string)
        con.commit()


        for t in transport_types:
            transport = t

            if(t == "Bus"):
                transport = "bus"
            if(t == "Tram"):
                transport = "tram"
            if(t == "UBahn"):
                transport = "subway"

            sql = "INSERT OR REPLACE INTO station_has_transport (station_vgn_code, transport_type) " + f'VALUES({vgn_id}, "{transport}");'
            cursor.execute(sql)
        con.commit()


def getJourneysForTransport(transport_type):
    start_time = time.time()
    print(f"get journeys for {transport_type}")
    journeys = []

    # JOURNEYS

    url = f'https://start.vag.de/dm/api/v1/fahrten/{transport_type}'
    response = requests.get(url).json()

    journey_ids = []

    for fahrt in response["Fahrten"]:
        journey_ids.append([transport_type, fahrt["Fahrtnummer"]])

    with Pool() as p:
        journeys = p.starmap(getJourneyForId, journey_ids)


    print("--- getJourney ---")
    print("--- %s seconds ---" % (time.time() - start_time))
    print("------------------")
    return journeys

def getJourneyForId(transport_type, id):
    return requests.get(f'https://start.vag.de/dm/api/v1/fahrten/{transport_type}/{id}').json()




def updateJourneys():

    journeys = []
    journeys += getJourneysForTransport('bus')
    journeys += getJourneysForTransport('tram')
    journeys += getJourneysForTransport('ubahn')

    start_time = time.time()

    add_journey_sql_list = []
    add_stop_sql_list = []

    for journey in journeys:
        line = journey["Linienname"]
        direction = re.findall(r'\d+', journey["Richtung"])[0]
        direction_text = journey["Richtungstext"]
        journey_id = journey["Fahrtnummer"]
        operating_day = int(datetime.datetime.fromisoformat(journey["Betriebstag"]).timestamp()) # convert the ISO-8601 string to UNIX timestamp
        transport_type = journey["Produkt"]
        if(transport_type == "Bus"): transport_type = "bus"
        if(transport_type == "Tram"): transport_type = "tram"
        if(transport_type == "UBahn"): transport_type = "subway"
        utilization = journey["Besetzgrad"]
        vehicle_number = ""

        cancelled = False
        additional_journey = False

        if('Fahrzeugnummer' in journey):
            vehicle_number = journey["Fahrzeugnummer"]
        if("FaelltAus" in journey):
            cancelled = journey["FaelltAus"]
        if("Zusatzfahrt" in journey):
            additional_journey <= journey["Zusatzfahrt"]


        # add journey to DB
        add_journey_sql = "INSERT OR REPLACE INTO journey (id, line, direction, destination_text, operating_day, transport_type, vehicle_id, utilization, cancelled, additional_journey) "
        add_journey_sql += f'VALUES({journey_id}, "{line}", {direction}, "{direction_text}", {operating_day}, "{transport_type}", "{vehicle_number}", "{utilization}", {cancelled}, {additional_journey});'

        add_journey_sql_list.append(add_journey_sql)
        #cursor.execute(add_journey_sql)
        #con.commit()


        # add all stops for journey to DB
        stops = journey["Fahrtverlauf"]

        for stop in stops:
            vgn_code = "NULL"
            stop_point = "NULL"
            planned_arrival = "NULL"
            planned_departure = "NULL"
            actual_arrival = "NULL"
            actual_departure = "NULL"
            boarding = True
            deboarding = True
            extra_stop = False
            drive_through = False

            if("VGNKennung" in stop):
                vgn_code = stop["VGNKennung"]
            if("Haltepunkt" in stop):
                stop_point = stop["Haltepunkt"]
            if("AnkunftszeitSoll" in stop):
                planned_arrival = int(datetime.datetime.fromisoformat(stop["AnkunftszeitSoll"]).timestamp()) # convert the ISO-8601 string to UNIX timestamp
            if("AbfahrtszeitSoll" in stop):
                planned_departure = int(datetime.datetime.fromisoformat(stop["AbfahrtszeitSoll"] ).timestamp()) # convert the ISO-8601 string to UNIX timestamp
            if("AnkunftszeitIst" in stop):
                actual_arrival = int(datetime.datetime.fromisoformat(stop["AnkunftszeitIst"] ).timestamp()) # convert the ISO-8601 string to UNIX timestamp
            if("AbfahrtszeitIst" in stop):
                actual_departure = int(datetime.datetime.fromisoformat(stop["AbfahrtszeitIst"] ).timestamp()) # convert the ISO-8601 string to UNIX timestamp
            if("Einsteigeverbot" in stop):
                boarding = not stop["Einsteigeverbot"]
            if("Aussteigeverbot" in stop):
                deboarding = not stop["Aussteigeverbot"]
            if("Zusatzhalt" in stop):
                extra_stop = stop["Zusatzhalt"]
            if("Durchfahrt" in stop):
                drive_through = stop["Durchfahrt"]

            add_stop_sql = "INSERT OR REPLACE INTO stop (station_vgn_code, journey_id, stop_point, planned_arrival, planned_departure, actual_arrival, actual_departure, boarding, deboarding, extra_stop, drive_through) "
            add_stop_sql += f'VALUES({vgn_code}, {journey_id}, "{stop_point}", {planned_arrival}, {planned_departure}, {actual_arrival}, {actual_departure}, {boarding}, {deboarding}, {extra_stop}, {drive_through});'

            add_journey_sql_list.append(add_stop_sql)

            #cursor.execute(add_stop_sql)
            #con.commit()

    # run station sqls
    for s in add_journey_sql_list:
        cursor.execute(s)
        con.commit()


    for s in add_stop_sql_list:
        cursor.execute(add_stop_sql)
        con.commit()


        con.commit()

    con.commit()

    print("--- update Journey ---")
    print("---   %s seconds   ---" % (time.time() - start_time))
    print("----------------------")


def execute_sql(sql):
    cursor.execute(sql)


def main():
    start_time = time.time()
    print("updating VAG Data")

    #updateStations()
    updateJourneys()


    print("---     all     ---")
    print("--- %s  seconds ---" % (time.time() - start_time))
    print("----------------------")



if __name__ == "__main__":
    main();






