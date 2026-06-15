from ._anvil_designer import RowTemplate1Template
from anvil import *
import anvil.server
import anvil.users

class RowTemplate1(RowTemplate1Template):
  def __init__(self, **properties):
    self.init_components(**properties)

    # 1. При первом создании строки один раз отрисовываем весь текст
    all_labels = self.get_components()

    station = self.item.get('stationId', 'Неизвестно')
    connector = self.item.get('connectorId', 'Неизвестно')
    time = self.item.get('startTime', '')
    rfid_code = self.item.get('user_rfid', 'Не указан')
    driver_email = self.item.get('user_email', 'Не указан') 

    current_user = anvil.users.get_user()
    is_admin = current_user and current_user['role'] == 'Admin'

    if is_admin:
      info_text = f"Станция: {station} | Коннектор: {connector}\nВодитель: {driver_email} ({rfid_code})\nНачата: {time}"
    else:
      info_text = f"Станция: {station} | Коннектор: {connector}\nНачата: {time}"

    if len(all_labels) >= 1:
      all_labels[0].text = "•"  # Колонка №
    if len(all_labels) >= 2:
      all_labels[1].text = info_text  # Информация о зарядке
    if len(all_labels) >= 3:
      all_labels[2].text = f"{self.item.get('totalKwh', 0)} кВт·ч"  # Энергия

  def update_kwh(self, new_kwh):
    """Метод бесшумного обновления ТОЛЬКО киловатт без перерисовки всей строки"""
    all_labels = self.get_components()
    if len(all_labels) >= 3:
      new_text = f"{new_kwh} кВт·ч"
      # Меняем текст только если цифра реально изменилась (это убирает моргание)
      if all_labels[2].text != new_text:
        all_labels[2].text = new_text

  @handle("button_1", "click")
  def button_1_click(self, **event_args):
    station_id = self.item['stationId']
    trans_id = self.item['transactionId']

    # Внедрение интерактивного двухконтурного подтверждения операции
    user_confirmed = confirm(
      text=f"Вы действительно хотите принудительно остановить зарядку на станции {self.item['stationId']} (Коннектор {self.item['connectorId']})?",
      title="Предупреждение об остановке",
      large=False,
      buttons=[("Да, остановить", True), ("Отмена", False)]
    )

    # Если пользователь нажал "Отмена" (False), прерываем выполнение метода
    if not user_confirmed:
      return

    # Если подтверждено (True) — запускаем стандартную логику RPC-вызова
    Notification("Запрос на остановку сессии отправлен...", title="OCPP Диспетчеризация", style="info").show()

    # Вызов твоей существующей серверной функции
    success = anvil.server.call('stop_session_for_station', station_id, trans_id)

    if success:
      Notification("Зарядная сессия успешно завершена", title="Успех", style="success").show()
      # Перезагружаем форму или обновляем данные
      self.parent.parent.refresh_data() 
    else:
      alert("Не удалось остановить сессию. Проверьте статус подключения зарядной станции.")
