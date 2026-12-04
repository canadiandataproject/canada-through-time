README

This data file is published by the Movebank Data Repository (www.datarepository.movebank.org). As of the time of publication, a version of this published animal tracking dataset can be viewed on Movebank (www.movebank.org) in the study "HawkWatch International Golden Eagles" (Movebank Study ID 171287018). Individual attributes in the data files are defined below, in the NERC Vocabulary Server at http://vocab.nerc.ac.uk/collection/MVB and in the Movebank Attribute Dictionary at www.movebank.org/node/2381. Metadata describing this data package are maintained at https://datacite.org.

This data package includes the following data files:
HawkWatch International Golden Eagles-argos.csv
HawkWatch International Golden Eagles-gps.csv
HawkWatch International Golden Eagles-reference-data.csv

Data package citation:
Smith JP (2019) Data from: Study "HawkWatch International Golden Eagles". Movebank Data Repository. https://doi.org/10.5441/001/1.95r77m9k

These data are represented in the following written publications:
Smith JP (2010) Raptor migration dynamics in New Mexico. In Cartron J-L E (ed) Raptors of New Mexico. University of New Mexico Press, Albuquerque, NM. p 29-67. ISBN: 978-0826341457

Goodrich LJ and Smith JP (2008) Raptor migration in North America. In Bildstein KL, Smith JP, Ruelas Inzunza E, and Veit RR (eds) State of North America’s Birds of Prey. Series in Ornithology 3. Nuttall Ornithological Club, Cambridge, MA, and American Ornithologist’s Union, Washington, DC. 

Smith JP, Vekasy M, Gross HP (2001) HawkWatch International expands Western Migratory Raptor Satellite Telemetry Project. North American Bird Bander 26(4): 199-200.

-----------

Terms of Use
This data file is licensed by the Creative Commons Zero (CC0 1.0) license. The intent of this license is to facilitate the re-use of works. The Creative Commons Zero license is a "no rights reserved" license that allows copyright holders to opt out of copyright protections automatically extended by copyright and other laws, thus placing works in the public domain with as little legal restriction as possible. However, works published with this license must still be appropriately cited following professional and ethical standards for academic citation.

We highly recommend that you contact the data creator if possible if you will be re-using or re-analyzing data in this file. Researchers will likely be interested in learning about new uses of their data, might also have important insights about how to properly analyze and interpret their data, and/or might have additional data they would be willing to contribute to your project. Feel free to contact us at support@movebank.org if you need assistance contacting data owners.

See here for the full description of this license
http://creativecommons.org/publicdomain/zero/1.0

-----------

Data Attributes
These definitions come from the Movebank Attribute Dictionary, available at www.movebank.org/node/2381.

algorithm marked outlier: Identifies events marked as outliers using a user-selected filter algorithm in Movebank. Outliers have the value TRUE.
THIS DATASET: Argos Doppler locations: The Douglas Argos Filter in Movebank was run in August 2019. Settings are Filter Method = Best Hybrid; keep_lc = 1; maxredun = 10; r_only = offset by one sec.; minrate = 100; ratecoef = 25; xmigrate = 10; xoverrun = 1.5; xdirect = 20; xangle = 150; xpercent = 20; testp_0a = 2; testp_bz = 3; Best of Day filter = not enabled. GPS locations: The Speed Filter in Movebank was run with settings max plausible speed = 35m/sec; max location error = 100 m; valid anchor algorithm. 

animal death comments: Comments about the death of the animal.
example: hit by a car

animal exact date of birth: The exact date on which animal was born.
example: 2001-10-31 00:00:00.000
format: yyyy-MM-dd HH:mm:ss.sss
units: if time is not included, day is determined by local time; if time is included, times are in UTC

animal ID: An individual identifier for the animal, provided by the data owner. This identifier can be a ring number, a name, the same as the associated tag ID, etc. If the data owner does not provide an Animal ID, an internal Movebank animal identifier is sometimes shown.
example: 91876A, Gary
same as: individual local identifier

animal life stage: The age class or life stage of the animal at the beginning of the deployment. Can be years or months of age or terms such as "adult", "subadult" and "juvenile". Best practice is to define units in the values if needed (e.g. "2 years").
example: juvenile, adult
units: not defined

animal ring ID: A number or color scheme for a band or ring attached to the animal.
example: 26225
units: none

animal sex: The sex of the animal. Allowed values are
m: male
f: female

animal taxon: The scientific name of the species on which the tag was deployed, as defined by the Integrated Taxonomic Information System (ITIS, www.itis.gov). If the species name can not be provided, this should be the lowest level taxonomic rank that can be determined and that is used in the ITIS taxonomy. Additional information can be provided using the term "taxon detail".
example: Buteo swainsoni
same as: species, individual taxon canonical name

Argos IQ: This quality indicator gives information on the transmitter in terms of two digits, X and Y. X is the first digit and indicates residual error on the frequency calculation; Y is the second digit and indicates transmitter oscillator frequency drift between two satellite passes. Values provided in Argos diagnostic data (definition from Argos User's Manual 2011). Values obtained through some Argos channels do not include leading 0s, so 1-digit values indicate X = 0 and blank values or values of "0" indicate both X and Y = 0. Allowed values are
X = 0: No calculation of residual frequency error (fewer than four messages received)
X = 1,2,3: Unsatisfactory convergence of calculation
X = 4: Residual frequency error > 1.5 Hz
X = 5: 0.15 Hz < residual frequency error < 1.5 Hz
X = 6: Residual frequency error < 0.15 Hz
Y = 0: No check on transmit frequency drift, as the two results are more than 12 hours apart.
Y = 1: Frequency discrepancy > 400 Hz. Probably due to transmit frequency discrepancy, change of oscillator, etc.
Y = 2: Previous location is less than 1/2 hour old. Frequency discrepancy > 30 Hz, i.e. F/F (over 10 min) >2.5 E-8
Y = 3: Frequency drift > 4 Hz/minute, i.e. F/F (10 min) > 1.10-7
Y = 4: Frequency drift < 4 Hz/minute, i.e. F/F (10 min) < 1.10-7
Y = 5: Frequency drift < 2 Hz/minute, i.e. F/F (10 min) < 5.10-8
Y = 6: Frequency drift < 1 Hz/minute, i.e. F/F (10 min) < 2.5 . 10-8
Y = 7: Frequency drift < 0.4 Hz/minute, i.e. F/F (10 min) < 1.10-8
Y = 8: Frequency drift < 0.2 Hz/minute, i.e. F/F (10 min) < 5.10-9

example: 68
units: none

Argos lat1: Solution 1. platform latitude in degrees and thousandths of degrees, Argos diagnostic data (definition from Argos User's Manual 2011).
example: 19.493
units: decimal degrees, WGS84 reference system

Argos lat2: Solution 2. platform latitude in degrees and thousandths of degrees, Argos diagnostic data (definition from Argos User's Manual 2011).
example: 14.773
units: decimal degrees, WGS84 reference system

Argos LC: The location class retrieved from Argos, Argos diagnostic data. Allowed values are 0, 1, 2, 3, A, B, and Z (definition from Argos User's Manual 2011).
example: A
units: none

Argos lon1: Solution 1. platform longitude in degrees and thousandths of degrees, Argos diagnostic data (definition from Argos User's Manual 2011).
example: 99.712
units: decimal degrees, WGS84 reference system

Argos lon2: Solution 2. platform longitude in degrees and thousandths of degrees, Argos diagnostic data (definition from Argos User's Manual 2011).
example: 120.286
units: decimal degrees, WGS84 reference system

Argos nb mes: The number of messages received [to calculate location], Argos diagnostic data (definition from Argos User's Manual 2011).
example: 8
units: none

Argos valid location algorithm: Indicates which of the two location estimates provided by Argos is the valid location, using a user-selected filter algorithm in Movebank. Allowed values are
1: The Argos filter algorithm has chosen the primary location (solution 1, lat1/lon1) as the valid location.
2: The Argos filter algorithm has chosen the alternate location (solution 2, lat2/lon2) as the valid location.

attachment type: The way a tag is attached to an animal. Values are chosen from a controlled list:
collar: The tag is attached by a collar around the animal's neck.
glue: The tag is attached to the animal using glue.
harness: The tag is attached to the animal using a harness.
implant: The tag is placed under the skin of the an animal.
tape: The tag is attached to the animal using tape.
other: user specified

comments: Additional information about events that is not described by other event data terms.
example: we observed the animal foraging (see photo BT25)

deploy off timestamp: The timestamp when the tag deployment ended.
example: 2009-10-01 12:00:00.000
format: yyyy-MM-dd HH:mm:ss.sss
units: UTC or GPS time, which is a few leap seconds different from UTC
same as: deploy off date

deploy on timestamp: The timestamp when the tag deployment started.
example: 2008-08-30 18:00:00.000
format: yyyy-MM-dd HH:mm:ss.sss
units: UTC or GPS time, which is a few leap seconds different from UTC
same as: deploy on date

deployment end comments: a description of the end of a tag deployment, such as cause of mortality or notes on the removal and/or failure of tag.
example: Data transmission stopped after 108 days. Cause unknown.

deployment ID: A unique identifier for the deployment of a tag on animal, provided by the data owner. If the data owner does not provide a Deployment ID, an internal Movebank deployment identifier may sometimes be shown.
example: Jane-Tag42

event ID: An identifier for the set of values associated with each event, i.e. sensor measurement. A unique event ID is assigned to every time-location or other time-measurement record in Movebank. If multiple measurements are included within a single row of a data file, they will share an event ID. If users import the same sensor measurement to Movebank multiple times, a separate event ID will be assigned to each.
example: 6340565
units: none

location error text: An estimate of the horizontal error of the location estimate, typically provided in the original data file, described using more than numbers. Units should be provided in the values. (If the values are purely numerical, use location error numerical.) Best practice is to define values and units using location error percentile and location accuracy comments.
example: > 25 ft
units: not defined

location lat: The geographic longitude of the location as estimated by the sensor. Positive values are east of the Greenwich Meridian, negative values are west of it.
example: -121.1761111
units: decimal degrees, WGS84 reference system

location long: The geographic longitude of the location as estimated by the sensor. Positive values are east of the Greenwich Meridian, negative values are west of it.
example: -121.1761111
units: decimal degrees, WGS84 reference system
same as: location long

manipulation type: The way in which the animal was manipulated during the deployment. Additional details about the manipulation can be provided using "manipulation comments". Values are chosen from a controlled list:
confined: The animal's movement was restricted to within a defined area.
none: The animal received no treatment other than the tag attachment.
relocated: The animal was released from a site other than the one at which it was captured.
manipulated other: The animal was manipulated in some other way, such as a physiological manipulation.

manually marked outlier: Identifies events flagged manually as outliers, typically using the Event Editor in Movebank, and may also include outliers identified using other methods. Outliers have the value TRUE.

sensor type: The type of sensor with which data were collected. All sensors are associated with a tag id, and tags can contain multiple sensor types. Values are chosen from a controlled list:
acceleration: The sensor collects acceleration data.
accessory measurements: The sensor collects accessory measurements, such as battery voltage.
Argos Doppler shift: The sensor is using Argos Doppler shift for determining position.
barometer: The sensor records air or water pressure.
bird ring: The animal is identified by a ring that has a unique ID.
GPS: The sensor uses GPS to find location and stores these.
magnetometer: The sensor records the magnetic field.
natural mark: The animal is identified by a natural marking.
radio transmitter: The sensor is a classical radio transmitter.
solar geolocator: The sensor collects light levels, which are used to determine position (for processed locations).
solar geolocator raw: The sensor collects light levels, which are used to determine position (for raw light-level measurements).

study name: The name of the study in Movebank.

study site: A location such as the deployment site or colony, or a location-related group such as the herd or pack name.
example: Pickerel Island North

tag ID: A unique identifier for the tag, provided by the data owner. If the data owner does not provide a tag ID, an internal Movebank tag identifier may sometimes be shown.
example: 2342
same as: tag local identifier

tag manufacturer name: The company or person that produced the tag.
example: Holohil

tag mass: The mass of the tag.
example: 24
units: grams

tag readout method: The way the data are received from the tag. Values are chosen from a controlled list:
satellite: Data are transferred via satellite.
phone network: Data are transferred via a phone network, such as GSM or AMPS.
other wireless: Data are transferred via another form of wireless data transfer, such as a VHF radio transmitter/receiver.
tag retrieval: The tag must be physically retrieved in order to obtain the data.

timestamp: The date and time a sensor measurement was taken.
example: 2008-08-14 18:31:00.000
format: yyyy-MM-dd HH:mm:ss.sss
units: UTC or GPS time, which is a few leap seconds different from UTC

visible: Determines whether an event is visible on the Movebank Search Map. Values are calculated automatically, with TRUE indicating the event has not been flagged as an outlier by "algorithm marked outlier", "import marked outlier" or "manually marked outlier", or that the user has overridden the results of these outlier attributes using "manually marked valid" = TRUE. Allowed values are TRUE or FALSE.

-----------

More Information
For more information about this repository, see www.movebank.org/node/15294, the FAQ at www.movebank.org/node/2220, or contact us at support@movebank.org.