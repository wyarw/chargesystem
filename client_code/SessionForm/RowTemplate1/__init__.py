from ._anvil_designer import RowTemplate1Template
from anvil import *
import anvil.server

class RowTemplate1(RowTemplate1Template):
  def __init__(self, **properties):
    self.init_components(**properties)

    # self.item содержит словарь с данными одной текущей сессии
    station = self.item.get('stationId', 'Неизвестно')
    connector = self.item.get('connectorId', 'Неизвестно')
    time = self.item.get('startTime', '')
    rfid_code = self.item.get('user_rfid', 'Не указан')
    driver_email = self.item.get('user_email', 'Не указан') 

    # Проверяем роль текущего пользователя
    current_user = anvil.users.get_user()
    is_admin = current_user and current_user['role'] == 'Admin'

    if is_admin:
      # Админ видит полную картину: Станцию, Коннектор, Email и RFID в скобках
      self.label_info.text = (
        f"Станция: {station} | Коннектор: {connector}\n"
        f"Водитель: {driver_email} ({rfid_code})\n"
        f"Начата: {time}"
      )
    else:
      # Обычный пользователь видит только сухую техническую инфу своей зарядки
      self.label_info.text = (
        f"Станция: {station} | Коннектор: {connector}\n"
        f"Начата: {time}"
      )

  # ИСПРАВЛЕНО под ваше имя кнопки со скриншота (button_1)
  @handle("button_1", "click")
  def button_1_click(self, **event_args):
    """Эта кнопка остановит СТРОГО ту сессию, напротив которой она нажата"""
    try:
      station_id = self.item.get('stationId')
      transaction_id = self.item.get('transactionId')

      if not transaction_id or not station_id:
        alert("Не удалось определить уникальный идентификатор транзакции")
        return

      # Отправляем точечный запрос на сервер
      data = anvil.server.call('stop_session_for_station', station_id, transaction_id)

      if data:
        # Показываем красивое бесшумное уведомление
        Notification(f"Зарядка на станции {station_id} успешно остановлена!", 
                     title="Статус сессии", 
                     style="success", 
                     timeout=2).show()

        # Автоматически перенаправляем на вкладку со станциями через Homepage
        main_homepage = get_open_form()
        if hasattr(main_homepage, 'load_content'):
          main_homepage.load_content("stations")
      else:
        alert("Станция отклонила запрос на остановку (Rejected).")

    except Exception as e:
      alert(f"Ошибка принудительной остановки: {e}")
