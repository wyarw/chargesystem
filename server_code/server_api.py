import anvil.server
import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables
import requests
from datetime import datetime
import psycopg2
import psycopg2.extras
import io
import json
import cv2
import numpy as np
from PIL import Image

CITRINEOS_API = "http://al-citrine.pack.local:8080"


def connect():
  connection = psycopg2.connect(dbname="citrine",
                                host="ocpp-db",
                                user="citrine",
                                password="citrine")
  return connection

def _headers():
  return {"accept" : "application/json", "Content-Type": "application/json"}

def get_connector_status():
  conn = connect()
  with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
    cur.execute('SELECT "stationId", "connectorId", "status" FROM public."Connectors"')
    rez = cur.fetchall()
    cur.close()
    conn.close()
    return rez


def get_rfid_history(rfid):
  conn = connect()
  with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
    cur.execute('''
                SELECT (t."totalKwh" * 1000)::text AS "totalKwh", 
                (t."createdAt") AS "startTime"
                FROM public."Transactions" t
                JOIN public."Authorizations" a
                ON t."authorizationId" = a.id
                WHERE a."idToken" = %s
                AND t."createdAt" >= date_trunc('month', current_date)
                ''',(rfid,))
    row = cur.fetchall()


    cur.close()
    conn.close()
    return row
    

@anvil.server.callable
def get_active_transactions():
  role, user_id, rfid = _current_user_role_and_id()
  conn = connect()

  with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
    if role == "Admin":
      cur.execute('''
                  SELECT t.id, t."transactionId", t."totalKwh", t."stationId", t."startTime", t."connectorId", a."idToken" AS "user_rfid"
                  FROM public."Transactions" t
                  JOIN public."Authorizations" a ON t."authorizationId" = a.id
                  WHERE t."isActive" = %s
                  ''', (True,))
    else:
      cur.execute('''
                  SELECT t.id, t."transactionId", t."totalKwh", t."stationId", t."startTime", t."connectorId", %s AS "user_rfid"
                  FROM public."Transactions" t
                  JOIN public."Authorizations" a ON t."authorizationId" = a.id
                  WHERE a."idToken" = %s AND t."isActive" = %s
                  ''', (rfid, rfid, True))

    rows = cur.fetchall()
    cur.close()
    conn.close()

  if rows:
    for row in rows:
      row['totalKwh'] = str(row["totalKwh"])
      row['startTime'] = row['startTime'].strftime("%Y-%m-%d %H:%M")
      if row.get('transactionId'):
        row['transactionId'] = int(row['transactionId'])

      user_record = app_tables.users.get(rfid=row['user_rfid'])
      if user_record:
        row['user_email'] = user_record['email']
      else:
        row['user_email'] = "Неизвестный аккаунт"

    return rows  
  return []
   

@anvil.server.callable
def _current_user_role_and_id():
  user = anvil.users.get_user()
  if not user:
    raise Exception("Пользователь не авторизован")
  return user['role'], user['email'], user['rfid']

@anvil.server.callable
def get_Stations_for_current_user():
  role, user_id, rfid = _current_user_role_and_id()

  if role == "Admin":
    rows = app_tables.anvilstations.search(admin=True)
  elif role == "VIP":
    rows = app_tables.anvilstations.search(VIP=True)
  else:
    rows = app_tables.anvilstations.search(user=True)

  connector_rows = get_connector_status()

  status_translation = {
    "Available": "Доступен",
    "Preparing": "Подготовка",
    "Charging": "Занято (Зарядка)",
    "SuspendedEV": "Ожидание авто",
    "Unavailable": "Недоступен",
    "Faulted": "Ошибка"
  }

  connector_map = {}
  for row in connector_rows:
    sid = row['stationId']      
    cid = row['connectorId']    
    raw_status = row['status']
    translated_status = status_translation.get(raw_status, raw_status)

    connector_map.setdefault(sid, []).append({
      "number": cid,
      "status": translated_status
    })

  anvilstations = []
  for r in rows:
    sid = r['citrineid']   

    station_connectors = connector_map.get(sid, [])

    station_connectors = sorted(station_connectors, key=lambda x: x['number'])

    c1_info = station_connectors[0] if len(station_connectors) > 0 else {"number": 1, "status": "Неизвестно"}
    c2_info = station_connectors[1] if len(station_connectors) > 1 else {"number": 2, "status": "Неизвестно"}

    anvilstations.append({
      "id": r['id'],
      "citrineid": r['citrineid'],
      "title": r['title'],
      "status1": c1_info['status'],  
      "status2": c2_info['status'],  
    })

  return anvilstations


@anvil.server.callable
def get_statistic_for_current_user():
  role, user_id, rfid = _current_user_role_and_id()
  conn = connect()
  
  with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
    if role == "Admin":
      cur.execute('''
                  SELECT (t."totalKwh" * 1000)::text AS "totalKwh", 
                         t."createdAt" AS "startTime",
                         a."idToken" AS "user_identity"
                  FROM public."Transactions" t
                  JOIN public."Authorizations" a ON t."authorizationId" = a.id
                  WHERE t."createdAt" >= date_trunc('month', current_date)
                  ORDER BY t."createdAt" DESC
                  ''')
    else:
      cur.execute('''
                  SELECT (t."totalKwh" * 1000)::text AS "totalKwh", 
                         t."createdAt" AS "startTime",
                         %s AS "user_identity"
                  FROM public."Transactions" t
                  JOIN public."Authorizations" a ON t."authorizationId" = a.id
                  WHERE a."idToken" = %s
                  AND t."createdAt" >= date_trunc('month', current_date)
                  ORDER BY t."createdAt" DESC
                  ''', (user_id, rfid))
                  
    rows = cur.fetchall()
    cur.close()
    conn.close()

  stat = []
  for r in rows:
    item = {
      "data": r['startTime'].strftime("%Y-%m-%d %H:%M"),
      "kwt": r['totalKwh']
    }
    if role == "Admin":
      # Сохраняем исходный RFID
      item["user"] = r['user_identity']  

      # ИСПРАВЛЕНО: Ищем email по сохраненному RFID в пользователях сайта
      user_record = app_tables.users.get(rfid=r['user_identity'])
      if user_record:
        item["user_email"] = user_record['email']
      else:
        item["user_email"] = "Неизвестный аккаунт"

    stat.append(item)

  return stat


@anvil.server.callable
def start_session_for_station(station_id,port_id):
  role, user_id, rfid = _current_user_role_and_id()
  row = app_tables.anvilstations.get(id=station_id)
  if not row:
    raise Exception("Станция не найдена")

  citrineid = row['citrineid']
  resp = requests.post(
    f"{CITRINEOS_API}/ocpp/1.6/evdriver/remoteStartTransaction?identifier={citrineid}&tenantId=1", 
    json={"connectorId": port_id, "idTag":rfid}, 
    headers=_headers())


  res = False
  try:
    data = resp.json()
    if isinstance(data, list) and len(data) > 0 and data[0].get("success") is True:
      res = True
  except Exception as e:
    pass
  return res


@anvil.server.callable
def stop_session_for_station(station_id,trans_id):
  resp = requests.post(
    f"{CITRINEOS_API}/ocpp/1.6/evdriver/remoteStopTransaction?identifier={station_id}&tenantId=1", 
    json={"transactionId": trans_id}, 
    headers=_headers())
  res = False
  try:
    data = resp.json()
    if isinstance(data, list) and len(data) > 0 and data[0].get("success") is True:
      res = True
  except Exception as e:
    pass
  return res


@anvil.server.callable
def stop_session(session_id):
  resp = requests.post(f"{CITRINEOS_API}/sessions/stop", json={"session_id": session_id}, headers=_headers())
  resp.raise_for_status()
  return resp.json()


def _row_to_dict(r):
  return {
    "id": r['id'],
    "station_id": r['station_id'],
    "start_time": r['start_time'],
    "end_time": r['end_time'],
    "energy_kwh": r['energy_kwh'],
    "cost": r['cost'],
    "status": r['status'],
  }


@anvil.server.callable
def get_monthly_statistics(month):
  role, user_id, rfid = _current_user_role_and_id()
  if role != "Admin":
    raise Exception("Доступ запрещён")
  rows = app_tables.statistics.search(month=month)
  return [{
    "user_id": r['user_id'],
    "month": r['month'],
    "total_sessions": r['total_sessions'],
    "total_energy": r['total_energy'],
    "total_cost": r['total_cost']
  } for r in rows]


@anvil.server.callable
def export_admin_report_csv(start_date_str, end_date_str):
  """
  Универсальная выгрузка для Админа за любой отрезок времени.
  Принимает даты строками из интерфейса, например: '2026-06-01' и '2026-06-15'
  """
  # 1. Двухконтурная защита (Вызывает твою функцию проверки прав)
  role, user_id, rfid = _current_user_role_and_id()
  if role != "Admin":
    raise Exception("Доступ запрещён: требуется роль Администратора")

  # 2. Формируем карту RFID -> Email из локальной таблицы пользователей Anvil
  users_rows = app_tables.users.search()
  rfid_to_user_map = {r['rfid']: r['email'] for r in users_rows if r['rfid']}

  # 3. Подключаемся к внешней PostgreSQL CitrineOS
  import csv, io
  output = io.StringIO()
  writer = csv.writer(output)

  # Записываем шапку CSV-файла
  writer.writerow(["ID Транзакции", "ID Станции", "Разъем", "Потреблено (кВтч)", "Дата завершения", "Email Сотрудника"])

  conn = connect()
  try:
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
      # ВАЖНО: Используем t."createdAt" вместо startTime, так как это реальное поле таблицы CitrineOS
      cur.execute('''
                  SELECT t.id AS "internal_id", 
                         t."transactionId" AS "ocpp_id",
                         t."stationId", 
                         t."connectorId",
                         (t."totalKwh" * 1000)::double precision AS "consumed_wh", 
                         t."createdAt" AS "timestamp",
                         a."idToken" AS "rfid"
                  FROM public."Transactions" t
                  JOIN public."Authorizations" a ON t."authorizationId" = a.id
                  WHERE t."isActive" = %s 
                  AND t."createdAt" >= %s::timestamp 
                  AND t."createdAt" <= %s::timestamp + interval '1 day'
                  ORDER BY t."createdAt" ASC
                  ''', (False, start_date_str, end_date_str))
      transactions = cur.fetchall()
      cur.close()
  except Exception as e:
    raise Exception(f"Ошибка при обращении к CitrineOS: {str(e)}")
  finally:
    conn.close()

  # 4. Проходим в цикле по транзакциям и "обогащаем" их данными из Anvil
  for trans in transactions:
    rfid = trans['rfid']
    user_email = rfid_to_user_map.get(rfid, f"Неизвестный RFID ({rfid})")

    # Переводим ватт-часы в киловатт-часы и округляем до сотых
    kwh_rounded = round(trans['consumed_wh'] / 1000, 2)

    writer.writerow([
      trans['ocpp_id'] or trans['internal_id'],
      trans['stationId'],
      trans['connectorId'],
      kwh_rounded,
      trans['timestamp'].strftime("%Y-%m-%d %H:%M:%S"),
      user_email
    ])

  file_name = f"report_{start_date_str}_to_{end_date_str}.csv"
  return anvil.BlobMedia("text/csv", output.getvalue().encode("utf-8"), name=file_name)


@anvil.server.callable
def get_current_month():
  from datetime import datetime
  return datetime.utcnow().strftime("%Y-%m")

@anvil.server.background_task
def auto_cron_send_data_to_1c():
  """
  Автономная фоновая задача ИС.
  Раз в месяц автоматически собирает закрытые транзакции за прошлый месяц,
  связывает их с кадрами из Anvil и отправляет JSON-пакет в 1С.
  """
  import json
  import requests
  from datetime import datetime, timedelta

  # 1. Технологические константы интеграции с 1С (задаются при внедрении на фирме)
  URL_1C_API = "http://company.local"
  TOKEN_1C = "AnvilSecureToken123"

  # 2. Автоматическое вычисление временных рамок ПРОШЛОГО месяца
  # Процесс запускается 1-го числа (например, 1 июня), значит нам нужен весь май
  today = datetime.utcnow()
  first_day_current_month = today.replace(day=1)
  last_day_prev_month = first_day_current_month - timedelta(days=1)
  prev_month_str = last_day_prev_month.strftime("%Y-%m") # Получим строку вида '2026-05'

  # 3. Извлечение кадрового реестра сотрудников из встроенных таблиц Anvil
  users_rows = app_tables.users.search()
  rfid_to_user_map = {r['rfid']: r['email'] for r in users_rows if r['rfid']}

  # 4. Выборка закрытых сессий за отчетный период из PostgreSQL CitrineOS
  conn = connect()
  export_payload = []
  try:
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
      cur.execute('''
                  SELECT t.id AS "internal_id", 
                         t."transactionId" AS "ocpp_id",
                         t."stationId", 
                         t."connectorId",
                         (t."totalKwh" * 1000)::double precision AS "consumed_wh", 
                         t."createdAt" AS "timestamp", 
                         a."idToken" AS "rfid"
                  FROM public."Transactions" t
                  JOIN public."Authorizations" a ON t."authorizationId" = a.id
                  WHERE t."isActive" = %s 
                  AND to_char(t."createdAt", 'YYYY-MM') = %s
                  ORDER BY t."createdAt" ASC
                  ''', (False, prev_month_str))
      transactions = cur.fetchall()
      cur.close()
  except Exception as db_error:
    # Если внешняя СУБД недоступна, пишем в лог сервера Anvil и аварийно завершаем таску
    print(f"[1C_CRON_ERROR]: Ошибка подключения к CitrineOS: {db_error}")
    return 
  finally:
    conn.close()

  # Если зарядок в прошлом месяце вообще не происходило — завершаем работу, сеть не спамим
  if not transactions:
    print(f"[1C_CRON_INFO]: Транзакции за месяц {prev_month_str} отсутствуют.")
    return 

  # 5. Трансформация данных и сборка универсального JSON-пакета (ETL)
  for trans in transactions:
    rfid = trans['rfid']
    user_email = rfid_to_user_map.get(rfid, f"Unknown_RFID_{rfid}")
    kwh_rounded = round(trans['consumed_wh'] / 1000, 2)

    export_payload.append({
      "employee_email": user_email, # Для 1С это идентификатор физлица для списания ГСМ
      "transaction_id": trans['ocpp_id'] or trans['internal_id'],
      "station_id": trans['stationId'],
      "connector_id": trans['connectorId'],
      "energy_kwh": kwh_rounded,
      "date_end": trans['timestamp'].strftime("%Y-%m-%d %H:%M:%S")
    })

  # 6. Инициирование межсистемного Push-запроса в 1С с Bearer-авторизацией
  headers = {
    "Content-Type": "application/json", 
    "Authorization": f"Bearer {TOKEN_1C}"
  }
  try:
    response = requests.post(URL_1C_API, json=export_payload, headers=headers, timeout=30)
    # Записываем статус ответа 1С в лог для аудита
    print(f"[1C_CRON_SUCCESS]: Данные за {prev_month_str} успешно отправлены. Статус 1С: {response.status_code}")
  except requests.exceptions.RequestException as network_error:
    print(f"[1C_CRON_ERROR]: Сетевой сбой отправки пакета в 1С: {network_error}")

