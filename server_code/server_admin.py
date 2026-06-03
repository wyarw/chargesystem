import anvil.server
import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables


@anvil.server.callable
def get_user_table():
  return app_tables.users.search(
    tables.order_by("email", ascending=True)
  )

@anvil.server.callable
def add_station(article_dict):
  rows = app_tables.anvilstations.search()
  ids = [r['id'] for r in rows if r['id'] is not None]
  max_id = max(ids) + 1 if ids else 1
  print(max_id)
  app_tables.anvilstations.add_row(
     id=max_id,
    **article_dict
  )


@anvil.server.callable
def edit_station(station, station_dict):
  # check that the article given is really a row in the ‘articles’ table
  if app_tables.anvilstations.has_row(station):
    station.update(**station_dict)
  else:
    raise Exception("Нет такой станции")


@anvil.server.callable
def delete_station(station):
  # check that the article being deleted exists in the Data Table
  if app_tables.anvilstations.has_row(station):
    station.delete()
  else:
    raise Exception("Станции не существует")


@anvil.server.callable
def add_user(article_dict):
  rows = app_tables.users.search()
  app_tables.users.add_row(
     **article_dict
  )


@anvil.server.callable
def edit_user(station, station_dict):
  # check that the article given is really a row in the ‘articles’ table
  if app_tables.users.has_row(station):
    station.update(**station_dict)
  else:
    raise Exception("Нет такой станции")


@anvil.server.callable
def delete_user(station):
  # check that the article being deleted exists in the Data Table
  if app_tables.users.has_row(station):
    station.delete()
  else:
    raise Exception("Станции не существует")


@anvil.server.callable
def admin_set_allowed_stations(email, station_ids):
  _ensure_admin()
  row = app_tables.users.get(email=email)
  if not row:
    raise Exception("Пользователь не найден в таблице users")
  row['allowed_stations'] = station_ids or []
  return {"status": "ok"}

@anvil.server.callable
def admin_list_users():
  _ensure_admin()
  return [{"email": r['email'], "role": r['role'], "allowed_stations": r['allowed_stations']} for r in app_tables.users.search()]

def _ensure_admin():
  user = anvil.users.get_user()
  if not user or user.get('role') != 'Admin':
    raise Exception("Доступ запрещён")
