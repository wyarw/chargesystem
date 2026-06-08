import anvil.server
import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables

    
def _ensure_admin():
  """Внутренняя проверка прав. Блокирует выполнение, если юзер не админ."""
  user = anvil.users.get_user()
  # Сначала строго проверяем, что user не None, а затем проверяем роль
  if not user or user['role'] != 'Admin':
    raise Exception("Доступ запрещён: требуются права администратора")
    

@anvil.server.callable
def get_user_table():
  _ensure_admin()  
  return app_tables.users.search(
    tables.order_by("email", ascending=True)
  )


@anvil.server.callable
def add_station(station_dict):
  _ensure_admin() 
  
  rows = app_tables.anvilstations.search()
  ids = [r['id'] for r in rows if r['id'] is not None]
  max_id = max(ids) + 1 if ids else 1
  
  app_tables.anvilstations.add_row(
    id=max_id,
    **station_dict
  )

@anvil.server.callable
def edit_station(station_row, station_dict):
  _ensure_admin() 
  if app_tables.anvilstations.has_row(station_row):
    station_row.update(**station_dict)
  else:
    raise Exception("Ошибка: указанная зарядная станция не найдена")

@anvil.server.callable
def delete_station(station_row):
  _ensure_admin()  
  if app_tables.anvilstations.has_row(station_row):
    station_row.delete()
  else:
    raise Exception("Ошибка: такой зарядной станции не существует")


@anvil.server.callable
def add_user(user_dict):
  _ensure_admin()  
  app_tables.users.add_row(**user_dict)

@anvil.server.callable
def edit_user(user_row, user_dict):
  _ensure_admin() 

  if app_tables.users.has_row(user_row):
    user_row.update(**user_dict)
  else:
    raise Exception("Ошибка: указанный пользователь не найден")

@anvil.server.callable
def delete_user(user_row):
  _ensure_admin()  
  
  if app_tables.users.has_row(user_row):
    user_row.delete()
  else:
    raise Exception("Ошибка: такого пользователя не существует")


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
  return [
    {
      "email": r['email'], 
      "role": r['role'], 
      "allowed_stations": r['allowed_stations']
    } for r in app_tables.users.search()
  ]

