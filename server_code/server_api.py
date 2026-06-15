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
import csv

CITRINEOS_API = "http://ocpp-core:8080"


def connect():
  return psycopg2.connect(
    dbname="citrine",
    host="ocpp-db",
    user="citrine",
    password="citrine"
  )


def _headers():
  return {"accept" : "application/json", "Content-Type": "application/json"}


def get_connector_status():
  conn = connect()
  try:
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
      cur.execute('SELECT "stationId", "connectorId", "status" FROM public."Connectors"')
      return cur.fetchall()
  finally:
    conn.close()


@anvil.server.callable
def get_active_transactions():
  role, user_id, rfid = _current_user_role_and_id()
  conn = connect()
  rows = []

  try:
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
      if role == "Admin":
        cur.execute('''
                    SELECT t.id, t."transactionId", t."totalKwh", t."stationId", t."startTime", t."connectorId", a."idToken" AS "user_rfid"
                    FROM public."Transactions" t
                    JOIN public."Authorizations" a ON t."authorizationId" = a.id
                    WHERE t."isActive" = %s
                    ORDER BY t.id ASC
                    ''', (True,)) # ДОБАВЛЕНА СОРТИРОВКА ДЛЯ АДМИНА
      else:
        cur.execute('''
                    SELECT t.id, t."transactionId", t."totalKwh", t."stationId", t."startTime", t."connectorId", a."idToken" AS "user_rfid"
                    FROM public."Transactions" t
                    JOIN public."Authorizations" a ON t."authorizationId" = a.id
                    WHERE a."idToken" = %s AND t."isActive" = %s
                    ORDER BY t.id ASC
                    ''', (rfid, True)) # ДОБАВЛЕНА СОРТИРОВКА ДЛЯ ЮЗЕРА
      rows = cur.fetchall()
  finally:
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


@anvil.server.callable(require_user=True)
def get_statistic_for_current_user():
  role, user_id, rfid = _current_user_role_and_id()
  conn = connect()
  rows = []

  try:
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
        # ИСПРАВЛЕНО: убрали лишний %s из SELECT, выбираем реальный idToken из базы
        cur.execute('''
                    SELECT (t."totalKwh" * 1000)::text AS "totalKwh", 
                           t."createdAt" AS "startTime",
                           a."idToken" AS "user_identity"
                    FROM public."Transactions" t
                    JOIN public."Authorizations" a ON t."authorizationId" = a.id
                    WHERE a."idToken" = %s
                    AND t."createdAt" >= date_trunc('month', current_date)
                    ORDER BY t."createdAt" DESC
                    ''', (rfid,))
      rows = cur.fetchall()
  finally:
    conn.close()

  stat = []
  for r in rows:
    item = {
      "data": r['startTime'].strftime("%Y-%m-%d %H:%M"),
      "kwt": r['totalKwh']
    }

    # ИСПРАВЛЕНО: Теперь формирование ответа безопасно для любой роли
    if role == "Admin":
      item["user"] = r['user_identity']  
      user_record = app_tables.users.get(rfid=r['user_identity'])
      item["user_email"] = user_record['email'] if user_record else "Неизвестный аккаунт"
    else:
      item["user_email"] = user_id  # Обычный юзер видит только свой email

    stat.append(item)
  return stat



@anvil.server.callable(require_user=True)
def start_session_for_station(station_id, port_id):
  role, user_id, rfid = _current_user_role_and_id()
  row = app_tables.anvilstations.get(id=station_id)
  if not row:
    raise Exception("Станция не найдена")

  if role != "Admin":
    if role == "VIP" and not row['VIP']:
      raise Exception("Доступ запрещён: станция не предназначена для VIP-пользователей")
    elif role != "VIP" and not row['user']:
      raise Exception("Доступ запрещён: у вас нет прав на использование этой станции")

  citrineid = row['citrineid']
  resp = requests.post(
    f"{CITRINEOS_API}/ocpp/1.6/evdriver/remoteStartTransaction?identifier={citrineid}&tenantId=1", 
    json={"connectorId": port_id, "idTag": rfid}, 
    headers=_headers())

  res = False
  try:
    data = resp.json()
    if isinstance(data, list) and len(data) > 0 and data[0].get("success") is True:
      res = True
  except Exception:
    pass
  return res


@anvil.server.callable(require_user=True)
def stop_session_for_station(station_id, trans_id):
  role, user_id, rfid = _current_user_role_and_id()

  # ЗАЩИТА: Проверка владельца транзакции.
  if role != "Admin":
    conn = connect()
    try:
      with conn.cursor() as cur:
        query = (
          "SELECT 1 FROM public.\"Transactions\" t "
          "JOIN public.\"Authorizations\" a ON t.\"authorizationId\" = a.id "
          "WHERE (t.\"transactionId\" = %s OR t.id = %s) "
          "AND a.\"idToken\" = %s AND t.\"isActive\" = %s"
        )
        # ИСПРАВЛЕНО: Преобразуем trans_id в строку с помощью str(trans_id), 
        # чтобы база данных могла сравнить его с текстовым полем transactionId
        cur.execute(query, (str(trans_id), trans_id, rfid, True))
        has_access = cur.fetchone()
        if not has_access:
          raise Exception("Доступ запрещён: вы можете останавливать только свои сессии зарядки")
    finally:
      conn.close()

  resp = requests.post(
    f"{CITRINEOS_API}/ocpp/1.6/evdriver/remoteStopTransaction?identifier={station_id}&tenantId=1", 
    json={"transactionId": trans_id}, 
    headers=_headers())

  res = False
  try:
    data = resp.json()

    # Если API вернуло список (как было заложено изначально)
    if isinstance(data, list) and len(data) > 0:
      # Проверяем первый элемент списка, поддерживая и булево значение, и строку "true"
      first_item = data[0]
      if first_item.get("success") is True or str(first_item.get("success")).lower() == "true":
        res = True

    # Если API вернуло обычный словарь (объект)
    elif isinstance(data, dict):
      if data.get("success") is True or str(data.get("success")).lower() == "true":
        res = True

  except Exception:
    pass

  return res


@anvil.server.callable
def export_admin_report_csv(start_date_str, end_date_str):
  role, user_id, rfid = _current_user_role_and_id()
  if role != "Admin":
    raise Exception("Доступ запрещён: требуется роль Администратора")

  users_rows = app_tables.users.search()
  rfid_to_user_map = {r['rfid']: r['email'] for r in users_rows if r['rfid']}

  output = io.StringIO()
  writer = csv.writer(output)
  writer.writerow(["ID Транзакции", "ID Станции", "Разъем", "Потреблено (кВтч)", "Дата завершения", "Email Сотрудника"])

  conn = connect()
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
                  AND t."createdAt" >= %s::timestamp 
                  AND t."createdAt" <= %s::timestamp + interval '1 day'
                  ORDER BY t."createdAt" ASC
                  ''', (False, start_date_str, end_date_str))
      transactions = cur.fetchall()
  except Exception as e:
    raise Exception(f"Ошибка при обращении к CitrineOS: {str(e)}")
  finally:
    conn.close()

  for trans in transactions:
    rfid_token = trans['rfid']
    user_email = rfid_to_user_map.get(rfid_token, f"Неизвестный RFID ({rfid_token})")
    kwh_rounded = round(trans['consumed_wh'] / 1000, 2)

    writer.writerow([
      trans['ocpp_id'] or trans['internal_id'],
      trans('stationId'),
      trans('connectorId'),
      kwh_rounded,
      trans('timestamp').strftime("%Y-%m-%d %H:%M:%S"),
      user_email])
    file_name = f"report_{start_date_str}to{end_date_str}.csv"
    return anvil.BlobMedia("text/csv", output.getvalue().encode("utf-8"), name=file_name)
