from ._anvil_designer import RowTemplate1Template
from anvil import *
import anvil.server
import anvil.users

class RowTemplate1(RowTemplate1Template):
  def __init__(self, **properties):
    self.init_components(**properties)

    # 1. ИСПРАВЛЕНО: Достаем текстовые поля по их физическому порядку в таблице
    all_labels = self.get_components()

    station = self.item.get('stationId', 'Неизвестно')
    connector = self.item.get('connectorId', 'Неизвестно')
    time = self.item.get('startTime', '')
    rfid_code = self.item.get('user_rfid', 'Не указан')
    driver_email = self.item.get('user_email', 'Не указан') 

    current_user = anvil.users.get_user()
    is_admin = current_user and current_user['role'] == 'Admin'

    if is_admin:
      info_text = (
        f"Станция: {station} | Коннектор: {connector}\n"
        f"Водитель: {driver_email} ({rfid_code})\n"
        f"Начата: {time}"
      )
    else:
      info_text = (
        f"Станция: {station} | Коннектор: {connector}\n"
        f"Начата: {time}"
      )

    kwh_text = f"{self.item.get('totalKwh', 0)} кВт·ч"

    # 2. ИСПРАВЛЕНО: Раскладываем текст строго по колонкам (1-я, 2-я, 3-я)
    if len(all_labels) >= 1:
      all_labels[0].text = "•"  # Колонка №

    if len(all_labels) >= 2:
      all_labels[1].text = info_text  # Колонка "Информация о зарядке"

    if len(all_labels) >= 3:
      all_labels[2].text = kwh_text  # Колонка "Энергия"

  def update_data(self, new_item):
    """Метод бесшумного обновления данных без мерцания интерфейса"""
    # Обновляем внутренний словарь данных строки
    self.item = new_item

    # Достаем текстовые поля ячеек
    all_labels = self.get_components()

    if len(all_labels) >= 3:
      # Меняем строго текст в третьей колонке (Энергия)
      kwh_text = f"{self.item.get('totalKwh', 0)} кВт·ч"

      # Если текст изменился, обновляем его (это исключит даже микро-мерцание текста)
      if all_labels[2].text != kwh_text:
        all_labels[2].text = kwh_text

  
  @handle("button_1", "click")
  def button_1_click(self, **event_args):
    """Эта кнопка остановит СТРОГО ту сессию, напротив которой она нажата"""
    try:
      station_id = self.item.get('stationId')
      transaction_id = self.item.get('transactionId')

      if not transaction_id or not station_id:
        alert("Не удалось определить уникальный идентификатор транзакции")
        return

      data = anvil.server.call('stop_session_for_station', station_id, transaction_id)

      if data:
        Notification(f"Зарядка на станции {station_id} успешно остановлена!", 
                     title="Статус сессии", 
                     style="success", 
                     timeout=2).show()

        main_homepage = get_open_form()
        if hasattr(main_homepage, 'load_content'):
          main_homepage.load_content("stations")
      else:
        alert("Станция отклонила запрос на остановку (Rejected).")

    except Exception as e:
      alert(f"Ошибка принудительной остановки: {e}")
