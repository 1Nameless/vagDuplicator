#! /usr/bin/env python3

import json, requests, sqlite3, datetime, re, time
from multiprocessing import Pool

con = None
cursor = None

def connectToDb(name):
    global con
    global cursor

    con = sqlite3.connect(name)
    cursor = con.cursor()

def updateStations():
    # load all stations
    url = "https://start.vag.de/dm/api/v1/haltestellen/VGN?name=%25"
    response = requests.get(url).json()

    station_values = []
    station_has_transport_values = []

    station_values, station_has_transport_values = getStationDataFromJson(response)

    writeStationDataToDB(station_values, station_has_transport_values)



def writeStationDataToDB(station, transport):

    if(station):
        station_sql = 'INSERT OR REPLACE INTO station (vgn_code, name, latitude, longitude) VALUES(?, ?, ?, ?)'
        cursor.executemany(station_sql, station)
        con.commit()

    if(transport):
        transport_sql = 'INSERT OR REPLACE INTO station_has_transport (station_vgn_code, transport_type) VALUES(?, ?)'
        cursor.executemany(transport_sql, transport)
        con.commit()


def getStationDataFromJson(json):

    if(json is None): return None

    station_values = []
    station_has_transport_values = []

    stations = json["Haltestellen"]


    for station in stations:
        name = station["Haltestellenname"]
        vgn_id = station["VGNKennung"]
        latitude = "NULL"
        longitude = "NULL"
        transport_types = []


        if("Latitude" in station):
            latitude = station["Latitude"]
        if("Longitude" in station):
            longitude = station["Longitude"]
        if("Produkte" in station):
            transport_types = station["Produkte"].split(sep=",")


        station_values.append((vgn_id, name, latitude, longitude))


        for t in transport_types:
            transport = t

            if(not t):
                continue
            if(t == "Bus"):
                transport = "bus"
            if(t == "Tram"):
                transport = "tram"
            if(t == "UBahn"):
                transport = "subway"

            station_has_transport_values.append((vgn_id, transport))

    return (station_values, station_has_transport_values)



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

    with Pool(50) as p:
        journeys = p.starmap(getJourneyForId, journey_ids)


    print("--- getJourney ---")
    print("--- %s seconds ---" % (time.time() - start_time))
    print("------------------")
    return journeys

def getJourneyForId(transport_type, id):
    return requests.get(f'https://start.vag.de/dm/api/v1/fahrten/{transport_type}/{id}').json()



def getJourneyValuesFromJson(journeys_json):

    journey_values = []
    stop_values = []

    for journey in journeys_json:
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

        v = (journey_id, line, direction, direction_text, operating_day, transport_type, vehicle_number, utilization, cancelled, additional_journey)
        journey_values.append(v)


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


            v = (vgn_code, journey_id, stop_point, planned_arrival, planned_departure, actual_arrival, actual_departure, boarding, deboarding, extra_stop, drive_through)
            stop_values.append(v)
    return

def getStopValuesFromJson():
    return


def updateJourneys():

    journeys = []
    journeys += getJourneysForTransport('bus')
    journeys += getJourneysForTransport('tram')
    journeys += getJourneysForTransport('ubahn')

    start_time = time.time()

    journey_values = []
    stop_values = []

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

        v = (journey_id, line, direction, direction_text, operating_day, transport_type, vehicle_number, utilization, cancelled, additional_journey)
        journey_values.append(v)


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


            v = (vgn_code, journey_id, stop_point, planned_arrival, planned_departure, actual_arrival, actual_departure, boarding, deboarding, extra_stop, drive_through)
            stop_values.append(v)


    # run station sqls

    add_journey_sql = "INSERT OR REPLACE INTO journey (id, line, direction, destination_text, operating_day, transport_type, vehicle_id, utilization, cancelled, additional_journey) "
    add_journey_sql += f'VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'

    cursor.executemany(add_journey_sql, journey_values)
    con.commit()


    add_stop_sql = "INSERT OR REPLACE INTO stop (station_vgn_code, journey_id, stop_point, planned_arrival, planned_departure, actual_arrival, actual_departure, boarding, deboarding, extra_stop, drive_through) "
    add_stop_sql += f'VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);'

    cursor.executemany(add_stop_sql, stop_values)
    con.commit()

    print("--- update db ---")
    print("---   %s seconds   ---" % (time.time() - start_time))
    print("----------------------")


def execute_sql(sql):
    cursor.execute(sql)


def main():
    start_time = time.time()
    print("updating VAG Data")

    connectToDb("test.db")

    updateStations()
    updateJourneys()


    print("---     all     ---")
    print("--- %s  seconds ---" % (time.time() - start_time))
    print("----------------------")



if __name__ == "__main__":
    main();






