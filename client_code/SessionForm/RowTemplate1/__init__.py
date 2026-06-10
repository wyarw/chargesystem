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

    # ИСПРАВЛЕНО под ваши имена со скриншота:
    # label_1 — это колонка "№"
    self.label_1.text = "Сессия"

    # label_2 — это колонка "Информация о зарядке"
    self.label_2.text = f"Станция: {station}\nКоннектор: {connector}\nНачата: {time}"

    # label_3 — это колонка "Энергия"
    kwh = self.item.get('totalKwh')
    self.label_3.text = f"{kwh if kwh is not None else 0} кВт·ч"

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
