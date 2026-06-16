from ._anvil_designer import StatisticTemplate
from anvil import *
import anvil.server
import anvil.users

class Statistic(StatisticTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.last_stat_data = None
    self.refresh_statistic()

  def refresh_statistic(self):
    try:
      stat = anvil.server.call_s('get_statistic_for_current_user')

      # Проверяем, изменились ли данные. Если нет - ничего не перерисовываем!
      if stat == self.last_stat_data:
        return

      self.last_stat_data = stat # Запоминаем новые данные

      numbers = [float(v['kwt']) for v in stat]
      total = sum(numbers)
      self.sum = f"{total:.3f}" 
      self.label_1.text = f"Статистика за этот месяц. Итого: {self.sum} кВт·ч."

      current_user = anvil.users.get_user()
      is_admin = current_user and current_user['role'] == 'Admin'

      if is_admin:
        # ... твой код видимости компонентов ...
        self.repeating_panel_1.items = stat
      else:
        # ... твой код видимости компонентов ...
        self.repeating_panel_2.items = stat

    except Exception as e:
      # Убираем alert, чтобы он не спамил каждые 2 секунды при сбое сети
      print(f"Ошибка загрузки истории: {e}")


  @handle("btn_download_report", "click")
  def btn_download_report_click(self, **event_args):
    if not self.date_picker_start.date or not self.date_picker_end.date:
      alert("Пожалуйста, выберите обе даты для формирования отчета.")
      return

    start_str = self.date_picker_start.date.strftime('%Y-%m-%d')
    end_str = self.date_picker_end.date.strftime('%Y-%m-%d')

    self.btn_download_report.text = "⌛ Формирование файла..."
    self.btn_download_report.enabled = False

    try:
      report_media = anvil.server.call('export_admin_report_csv', start_str, end_str)

      anvil.media.download(report_media)

    except Exception as e:
      alert(f"Не удалось выгрузить отчет: {str(e)}")

    finally:
      self.btn_download_report.text = "📥 СКАЧАТЬ ОТЧЕТ ПО ЗАРЯДКАМ (CSV)"
      self.btn_download_report.enabled = True
