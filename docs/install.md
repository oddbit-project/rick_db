# Installation

The recommended installation procedure is to use the available pip package.

## Required dependencies

RickDb requires the following dependencies:

- Python 3.10 or later
- toml
- setuptools

For **PostgreSQL** support, install one of the optional extras, which provide the psycopg2 driver:

```shell
$ pip install "rick-db[pgsql]"         # builds psycopg2 from source
$ pip install "rick-db[pgsql-binary]"  # prebuilt psycopg2-binary wheel
```

**SQLite3** support is included in Python's standard library — no additional dependencies are needed.

For **ClickHouse** support, install the optional `clickhouse-connect` dependency:

- clickhouse-connect

Please note, most platforms have both psycopg2 and setuptools available as a separate, binary installed package.

Installing psycopg2 and setuptools in Ubuntu:
```shell
$ sudo apt install python3-setuptools python3-psycopg2
```

## Installing from package

RickDb is available in [PyPi](https://pypi.org/project/rick-db/) as a package, and can easily be installed using pip:
```shell
$ pip install rick-db                # SQLite only
$ pip install "rick-db[pgsql-binary]"  # with PostgreSQL support
```

## Installing from source

1. clone the repository to a folder:
```shell
$ git clone https://github.com/oddbit-project/rick_db.git
$ cd rick_db
rick_db$
```

2. install the package:
```shell
rick_db$ pip install .
```
