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
      # ИСПРАВЛЕНО: Добавлено поле t."transactionId" в выборку
      cur.execute('''
                  SELECT t.id, t."transactionId", t."totalKwh", t."stationId", t."startTime", t."connectorId", a."idToken" AS "user_rfid"
                  FROM public."Transactions" t
                  JOIN public."Authorizations" a ON t."authorizationId" = a.id
                  WHERE t."isActive" = %s
                  ''', (True,))
    else:
      # ИСПРАВЛЕНО: Добавлено поле t."transactionId" в выборку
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
      # Подстраховка: если вдруг в БД оно пришло как int, преобразуем в обычное число/строку для Anvil
      if row.get('transactionId'):
        row['transactionId'] = int(row['transactionId'])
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

  # 1. Получаем список разрешенных станций из внутренней базы Anvil
  if role == "Admin":
    rows = app_tables.anvilstations.search(admin=True)
  elif role == "VIP":
    rows = app_tables.anvilstations.search(VIP=True)
  else:
    rows = app_tables.anvilstations.search(user=True)

  # 2. Запрашиваем реальные статусы из внешней базы PostgreSQL ядра CitrineOS
  connector_rows = get_connector_status()

  # Словарь перевода статусов OCPP на русский язык
  status_translation = {
    "Available": "Доступен",
    "Preparing": "Подготовка",
    "Charging": "Занято (Зарядка)",
    "SuspendedEV": "Ожидание авто",
    "Unavailable": "Недоступен",
    "Faulted": "Ошибка"
  }

  # 3. Строим гибкую карту: { 'ИмяСтанции': [список словарей с реальными номерами и статусами разъемов] }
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

    # Получаем список реальных разъемов для этой станции
    station_connectors = connector_map.get(sid, [])

    # Сортируем разъемы по возрастанию их номеров в базе
    station_connectors = sorted(station_connectors, key=lambda x: x['number'])

    # Вытаскиваем первый и второй доступные разъемы
    c1_info = station_connectors[0] if len(station_connectors) > 0 else {"number": 1, "status": "Неизвестно"}
    c2_info = station_connectors[1] if len(station_connectors) > 1 else {"number": 2, "status": "Неизвестно"}

    anvilstations.append({
      "id": r['id'],
      "citrineid": r['citrineid'],
      "title": r['title'],
      # СИНТАКСИС ИСПРАВЛЕН: Передаем чистую строку статуса напрямую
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
      # Админ видит ВСЕ транзакции за месяц и email (или RFID) тех, кто заряжался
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
      # Обычный пользователь видит только свои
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
    # Если зашел админ, добавляем поле с инфой о пользователе для колонки в таблице
    if role == "Admin":
      item["user"] = r['user_identity']  # Выведет RFID или Email в зависимости от связки БД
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
  # Проверяем ответ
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
  # Проверяем ответ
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
def export_user_history_csv():
  """Экспорт истории пользователя в CSV"""
  role, user_id, rfid = _current_user_role_and_id()
  rows = app_tables.sessions.search(user_id=user_id)

  output = io.StringIO()
  writer = csv.writer(output)
  writer.writerow(["id", "station_id", "start_time", "end_time", "energy_kwh", "cost", "status"])
  for r in rows:
    writer.writerow([
      r['id'], r['station_id'], r['start_time'], r['end_time'],
      r['energy_kwh'], r['cost'], r['status']
    ])

  return anvil.BlobMedia("text/csv", output.getvalue().encode("utf-8"), name="history.csv")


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
def export_monthly_statistics_csv(month):
  role, user_id, rfid = _current_user_role_and_id()
  if role != "Admin":
    raise Exception("Доступ запрещён")
  rows = app_tables.statistics.search(month=month)
  import io, csv
  output = io.StringIO()
  writer = csv.writer(output)
  writer.writerow(["user_id", "month", "total_sessions", "total_energy", "total_cost"])
  for r in rows:
    writer.writerow([r['user_id'], r['month'], r['total_sessions'], r['total_energy'], r['total_cost']])
  return anvil.BlobMedia("text/csv", output.getvalue().encode("utf-8"), name=f"stats_{month}.csv")


@anvil.server.callable
def get_current_month():
  from datetime import datetime
  return datetime.utcnow().strftime("%Y-%m")


@anvil.server.callable
def my_image_classifier(img_file):
  img = Image.open(io.BytesIO(img_file.get_bytes()))
  img = img.convert('RGB')
  np_img = np.array(img)
  detector = cv2.QRCodeDetector()
  data, points, _ = detector.detectAndDecode(np_img)

  if data:
    try:
      # если внутри QR‑кода JSON
      parsed = json.loads(data)
      return parsed
    except json.JSONDecodeError:
      # если там просто строка, вернём как есть
      return {"raw": data}
  else:
    return {"error": "QR not detected"}
