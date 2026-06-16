from ._anvil_designer import StatisticTemplate
from anvil import *
import anvil.server
import anvil.users
import time

class Statistic(StatisticTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.last_stat_data = None 
    self.refresh_statistic()

  def refresh_statistic(self):
    try:
      current_user = anvil.users.get_user()
      is_admin = current_user and current_user['role'] == 'Admin'

      if is_admin:
        self.data_grid_admin.visible = True
        self.data_grid_user.visible = False
        self.date_picker_start.visible = True
        self.date_picker_end.visible = True
        self.btn_download_report.visible = True
        self.label_2.visible = True 
        self.label_3.visible = True
      else:
        self.data_grid_admin.visible = False
        self.data_grid_user.visible = True
        self.date_picker_start.visible = False
        self.date_picker_end.visible = False
        self.btn_download_report.visible = False
        self.label_2.visible = False
        self.label_3.visible = False 

      stat = anvil.server.call_s('get_statistic_for_current_user')

      if stat == self.last_stat_data:
        return
      self.last_stat_data = stat

      numbers = []
      for v in stat:
        val = v.get('kwt')
        if val is not None:
          numbers.append(float(val))
        else:
          numbers.append(0.0)

      total = sum(numbers)
      self.sum = f"{total:.3f}" 
      self.label_1.text = f"Статистика за этот месяц. Итого: {self.sum} кВт·ч."

      if is_admin:
        self.repeating_panel_1.items = stat
      else:
        self.repeating_panel_2.items = stat

    except Exception as e:
      alert(f"Ошибка загрузки истории: {e}")
      print(f"Ошибка: {e}")


  @handle("btn_download_report", "click")
  def btn_download_report_click(self, **event_args):
    if not self.date_picker_start.date or not self.date_picker_end.date:
      alert("Пожалуйста, выберите обе даты для формирования отчета.")
      return
  
    start_str = self.date_picker_start.date.strftime('%Y-%m-%d')
    end_str = self.date_picker_end.date.strftime('%Y-%m-%d')
  
    self.btn_download_report.text = "⌛ Формирование файла..."
    self.btn_download_report.enabled = False
  
    time.sleep(0.1)
  
    try:
      report_media = anvil.server.call('export_admin_report_csv', start_str, end_str)
      anvil.media.download(report_media)
  
    except Exception as e:
      alert(f"Не удалось выгрузить отчет: {str(e)}")
  
    finally:
      self.btn_download_report.text = "📥 СКАЧАТЬ ОТЧЕТ ПО ЗАРЯДКАМ (CSV)"
      self.btn_download_report.enabled = True
