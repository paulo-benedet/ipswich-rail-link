# Ipswich RailLink

Coursework prototype for IpswichRail, University of Suffolk MSc Computer Science, Managing Project and Teams. See the accompanying assessment pack for the project plan, evidence and presentation.

Group members: [enter the full group names]

## Run the demo

Use Python 3.12 or 3.13. SQLite is the default and uses a local file. The first run needs access to install Django 5.2. Use a new database for this Django version. The earlier PHP data does not import automatically.

On a Mac, extract the project and open **Start RailLink.command**. It creates the virtual environment, applies the migrations, populates the timetable and starts the localhost server. Keep Terminal open and visit http://127.0.0.1:8000/.

To run manually on macOS or Linux:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000
```

On Windows PowerShell, create the environment with `py -3.12 -m venv .venv` and substitute `& .\.venv\Scripts\python.exe` for `python` in the remaining commands. The seed command can run again on later dates without duplicating services or overwriting existing bookings.

## What to demonstrate

1. Create a passenger account, log out and log back in.
2. Search Ipswich to London Liverpool Street for tomorrow. Check times, fares and seats left.
3. Book a seat with a fictional passenger name and copy the booking reference.
4. Open **My bookings** and search for the reference. Open the booking and change to a later departure on the same route.
5. Cancel the booking and confirm that the seat returns to availability.
6. In another Terminal window with the same virtual environment, run `python manage.py createsuperuser`. Use that staff account at http://127.0.0.1:8000/admin/. View the booking and create or edit an unbooked departure. Use a private password and avoid displaying it in the recording.

The prototype supports one passenger per booking. Cancellation keeps a read-only record. Fares, departures and capacities use sample data. The local settings are for a classroom demo.

## Optional MySQL configuration

Use an empty database called `raillink_django` with an application user that can run migrations. Use the MySQL-compatible `mysqlclient` dependencies for your operating system. On macOS, the client development libraries and `pkg-config` may be needed.

```sh
python -m pip install -r requirements-mysql.txt
export RAILLINK_DB=mysql
export DB_NAME=raillink_django
export DB_HOST=127.0.0.1
export DB_PORT=3306
export DB_USER=raillink
read -rs 'DB_PASSWORD?MySQL password: '
export DB_PASSWORD
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

The hidden password prompt above uses macOS zsh. In another shell set the same variable using that shell's password prompt. SQLite and MySQL keep independent data. Repeat the migrations and seed command before changing databases. Use the SQLite configuration for the presentation unless the group has rehearsed the MySQL setup.

## Tests and source

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test -v 2
```

- `config/` contains project settings and URL routing.
- `rail/models.py` defines stations, departures and bookings.
- `rail/booking.py` handles transactional seat reservations and changes.
- `rail/views.py` handles requests, while `rail/templates/` renders pages.
- `rail/static/rail/` contains the readable CSS and mobile menu toggle.
- `rail/admin.py` configures staff tools for timetable management and booking inspection.
- `rail/tests.py` contains the automated functional checks.

GitHub repository: [insert the group repository URL before submission].
