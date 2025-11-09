#! /bin/env python3

import unittest, json, sqlite3
from pathlib import Path

from vagDuplicator import getStationDataFromJson, connectToDb, writeStationDataToDB



class testVagDuplicator_writeStationDataToDB(unittest.TestCase):


  def setUp(self):
    self.conn = sqlite3.connect('unittest.db')

    #setup tables in db
    create_tables_sql = Path("createTables.sql").read_text()

    self.conn.executescript(create_tables_sql)

    connectToDb("unittest.db")

  def tearDown(self):
    Path.unlink("unittest.db")

  def test_updating_station_name(self):

    station = [(123, "Bahnhof", 12.34, 56.78)]
    writeStationDataToDB(station, None)

    res_one = self.conn.execute("SELECT * FROM station").fetchone()
    self.assertEqual(res_one, (123, "Bahnhof", 12.34, 56.78))


    station_updated = [(123, "Hauptbahnhof", 12.34, 56.78)]
    writeStationDataToDB(station_updated, None)

    res_two = self.conn.execute("SELECT * FROM station").fetchone()
    self.assertEqual(res_two, (123, "Hauptbahnhof", 12.34, 56.78))


  def test_updating_station_lat_lng(self):

    station = [(123, "Bahnhof", 12.34, 56.78)]
    writeStationDataToDB(station, None)

    res_one = self.conn.execute("SELECT * FROM station").fetchone()
    self.assertEqual(res_one, (123, "Bahnhof", 12.34, 56.78))


    station_updated = [(123, "Bahnhof", 5.12, 16.9)]
    writeStationDataToDB(station_updated, None)

    res_two = self.conn.execute("SELECT * FROM station").fetchone()
    self.assertEqual(res_two, (123, "Bahnhof", 5.12, 16.9))



  def test_writes_to_db(self):

    station = [(123, "Bahnhof", 12.34, 56.78)]
    transport = [(123, "subway")]
    writeStationDataToDB(station, transport)


    # check result

    res_station = self.conn.execute("SELECT * FROM station").fetchone()
    self.assertEqual(res_station, (123, "Bahnhof", 12.34, 56.78))


    res_transport = self.conn.execute("SELECT * FROM station_has_transport").fetchone()
    self.assertEqual(res_transport, (123, "subway"))




  def test_runs_with_None(self):
    writeStationDataToDB(None, None)
    self.assertTrue(True)


class testVagDuplicator_getStationDataFromJson(unittest.TestCase):

    def test_runs(self):

        getStationDataFromJson(None)

        self.assertTrue(True)


    def test_returnsNotNone(self):

        jsonString = """{
  "Metadata": {
    "Version": "Puls-API-v1.2.3",
    "Timestamp": "2025-10-30T20:39:32+01:00"
  },
  "Haltestellen": [
    {
      "Haltestellenname": "Nürnberg Hauptbahnhof (Nürnberg)",
      "VAGKennung": "HBF,HB",
      "VGNKennung": 510,
      "Longitude": 11.0817969774928,
      "Latitude": 49.446372198251,
      "Produkte": "Bus,Tram,UBahn"
    }
  ]
}"""
        jsonData = json.loads(jsonString)


        a, b = getStationDataFromJson(jsonData)


        self.assertIsNotNone(a)
        self.assertIsNotNone(b)


    def test_returnsCorrectValues(self):

        jsonString = """{
  "Metadata": {
    "Version": "Puls-API-v1.2.3",
    "Timestamp": "2025-10-30T20:39:32+01:00"
  },
  "Haltestellen": [
    {
      "Haltestellenname": "Nürnberg Hauptbahnhof (Nürnberg)",
      "VAGKennung": "HBF,HB",
      "VGNKennung": 510,
      "Longitude": 11.0817969774928,
      "Latitude": 49.446372198251,
      "Produkte": "Bus,Tram,UBahn"
    }
  ]
}"""
        jsonData = json.loads(jsonString)


        a, b = getStationDataFromJson(jsonData)


        self.assertEqual(a, [(510, "Nürnberg Hauptbahnhof (Nürnberg)", 49.446372198251, 11.0817969774928)])
        self.assertIn((510, "bus"), b)
        self.assertIn((510, "tram"), b)
        self.assertIn((510, "subway"), b)



    def test_worksWithEmptyProdukte(self):

      jsonString = """{
  "Metadata": {
    "Version": "Puls-API-v1.2.3",
    "Timestamp": "2025-10-30T20:39:32+01:00"
  },
  "Haltestellen": [
    {
      "Haltestellenname": "Nürnberg Hauptbahnhof (Nürnberg)",
      "VAGKennung": "HBF,HB",
      "VGNKennung": 510,
      "Longitude": 11.0817969774928,
      "Latitude": 49.446372198251,
      "Produkte": ""
    }
  ]
}"""
      jsonData = json.loads(jsonString)


      a, b = getStationDataFromJson(jsonData)

      self.assertEqual(a, [(510, "Nürnberg Hauptbahnhof (Nürnberg)", 49.446372198251, 11.0817969774928)])
      self.assertFalse(b) # checks if array b is empty


    def test_worksWithMissingProdukte(self):

      jsonString = """{
  "Metadata": {
    "Version": "Puls-API-v1.2.3",
    "Timestamp": "2025-10-30T20:39:32+01:00"
  },
  "Haltestellen": [
    {
      "Haltestellenname": "Nürnberg Hauptbahnhof (Nürnberg)",
      "VAGKennung": "HBF,HB",
      "VGNKennung": 510,
      "Longitude": 11.0817969774928,
      "Latitude": 49.446372198251
    }
  ]
}"""
      jsonData = json.loads(jsonString)


      a, b = getStationDataFromJson(jsonData)

      self.assertEqual(a, [(510, "Nürnberg Hauptbahnhof (Nürnberg)", 49.446372198251, 11.0817969774928)])
      self.assertFalse(b) # checks if array b is empty



    def test_worksWithMissingCoordinates(self):

      jsonString = """{
  "Metadata": {
    "Version": "Puls-API-v1.2.3",
    "Timestamp": "2025-10-30T20:39:32+01:00"
  },
  "Haltestellen": [
    {
      "Haltestellenname": "Nürnberg Hauptbahnhof (Nürnberg)",
      "VAGKennung": "HBF,HB",
      "VGNKennung": 510,
      "Produkte": "Bus,Tram,UBahn"
    }
  ]
}"""
      jsonData = json.loads(jsonString)


      a, b = getStationDataFromJson(jsonData)

      self.assertEqual(a, [(510, "Nürnberg Hauptbahnhof (Nürnberg)", "NULL", "NULL")])
      self.assertIn((510, "bus"), b)
      self.assertIn((510, "tram"), b)
      self.assertIn((510, "subway"), b)




    def test_worksWithMultipleStations(self):

      jsonString = """{
  "Metadata": {
    "Version": "Puls-API-v1.2.3",
    "Timestamp": "2025-10-31T15:25:59+01:00"
  },
  "Haltestellen": [
    {
      "Haltestellenname": "Nürnberg Hauptbahnhof (Nürnberg)",
      "VAGKennung": "HBF,HB",
      "VGNKennung": 510,
      "Longitude": 11.0817969774928,
      "Latitude": 49.446372198251,
      "Produkte": "Bus,Tram,UBahn"
    },
    {
      "Haltestellenname": "Fürth Hauptbahnhof (Fürth)",
      "VAGKennung": "F-HB,FH",
      "VGNKennung": 2110,
      "Longitude": 10.9902092040669,
      "Latitude": 49.4701197084622,
      "Produkte": "Bus,UBahn"
    },
    {
      "Haltestellenname": "Erlangen Hauptbahnhof (Erlangen)",
      "VAGKennung": "BFPL",
      "VGNKennung": 3110,
      "Longitude": 11.0017765594459,
      "Latitude": 49.5960193066965,
      "Produkte": "Bus"
    }
  ]
}"""


      jsonData = json.loads(jsonString)

      a, b = getStationDataFromJson(jsonData)

      self.assertIn((510, "Nürnberg Hauptbahnhof (Nürnberg)", 49.446372198251, 11.0817969774928), a)
      self.assertIn((2110, "Fürth Hauptbahnhof (Fürth)", 49.4701197084622, 10.9902092040669), a)
      self.assertIn((3110, "Erlangen Hauptbahnhof (Erlangen)", 49.5960193066965, 11.0017765594459), a)
      self.assertEqual(len(a), 3)

      self.assertIn((510, "bus"), b)
      self.assertIn((510, "tram"), b)
      self.assertIn((510, "subway"), b)

      self.assertIn((2110, "bus"), b)
      self.assertIn((2110, "subway"), b)

      self.assertIn((3110, "bus"), b)

      self.assertEqual(len(b), 6)


if __name__ == '__main__':
    unittest.main()
























