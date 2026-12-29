# Requirements specification

Version 1 is the outline taken from the maintenance manager's request. Version 2
items were added after the prototype was run on the sample data.

## Functional requirements

| ID  | Requirement | Version |
|-----|-------------|---------|
| R1  | Read temperature, vibration and current data for one or more motors from one or more CSV files | 1 |
| R2  | Clean the data: missing values, duplicate time stamps, impossible readings; count every correction | 1 |
| R3  | Calculate minimum, maximum, mean, standard deviation and trend per motor and sensor | 1 |
| R4  | Compare readings with user-defined limits and classify each motor Normal, Warning or Alarm | 1 |
| R5  | Log events and errors to a file | 1 |
| R6  | Write a summary report as text, CSV and charts | 1 |
| R7  | Provide a menu so that a technician can choose files and change limits | 1 |
| R8  | Ignore isolated spikes: an Alarm needs a set number of consecutive readings above the limit | 2 |
| R9  | Allow a different rated current for each motor | 2 |
| R10 | Store limits in a configuration file and reject invalid limits | 2 |
| R11 | Report file problems (missing, empty, wrong columns) in plain language and keep running | 2 |
| R12 | Estimate the time until a rising trend reaches the alarm limit | 2 |

## Non-functional requirements

| ID  | Requirement | Measure |
|-----|-------------|---------|
| N1  | Performance | One week of data for one motor (10,080 rows) analysed in under 2 seconds |
| N2  | Usability   | A technician can analyse a file in no more than four menu choices |
| N3  | Maintainability | PEP 8 checked by flake8, a docstring for every public item, at least 90 % test coverage |
| N4  | Portability | Python 3.10 or later on Windows or Linux; only matplotlib is needed at run time |
| N5  | Data safety | The source CSV files are never changed |
