from ._anvil_designer import StatisticTemplate
from anvil import *
import anvil.server
import anvil.users

class Statistic(StatisticTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_statistic()

  def refresh_statistic(self):
    try:
      stat = anvil.server.call_s('get_statistic_for_current_user')

      numbers = [float(v['kwt']) for v in stat]
      total = sum(numbers)
      self.sum = f"{total:.2f}" 
      self.label_1.text = f"Статистика за этот месяц. Итого: {self.sum} кВт."

      current_user = anvil.users.get_user()
      is_admin = current_user and current_user['role'] == 'Admin'

      if is_admin:
        self.data_grid_admin.visible = True
        self.data_grid_user.visible = False

        # Показываем админские элементы
        self.date_picker_start.visible = True
        self.date_picker_end.visible = True
        self.btn_download_report.visible = True

        # ИСПРАВЛЕНО: Вручную включаем видимость текстовых надписей для Админа
        self.label_2.visible = True # Подставь сюда имя левого лейбла
        self.label_3.visible = True # Подставь сюда имя правого лейбла

        self.repeating_panel_1.items = stat
      else:
        self.data_grid_admin.visible = False
        self.data_grid_user.visible = True

        # Прячем админские элементы
        self.date_picker_start.visible = False
        self.date_picker_end.visible = False
        self.btn_download_report.visible = False

        # ИСПРАВЛЕНО: Вручную полностью скрываем текстовые надписи от Пользователя
        self.label_2.visible = False # Подставь сюда имя левого лейбла
        self.label_3.visible = False # Подставь сюда имя правого лейбла

        self.repeating_panel_2.items = stat

    except Exception as e:
      alert(f"Ошибка загрузки истории: {e}")


  @handle("btn_download_report", "click")
  def btn_download_report_click(self, **event_args): # ИСПРАВЛЕНО: Стандартный формат аргументов события
    """Обработчик нажатия на кнопку скачивания отчета"""
    # 1. Проверяем, выбрал ли админ обе даты
    if not self.date_picker_start.date or not self.date_picker_end.date:
      alert("Пожалуйста, выберите обе даты для формирования отчета.")
      return

    # 2. Конвертируем даты из объектов datetime в строки формата YYYY-MM-DD
    start_str = self.date_picker_start.date.strftime('%Y-%m-%d')
    end_str = self.date_picker_end.date.strftime('%Y-%m-%d')

    # Визуальный индикатор загрузки
    self.btn_download_report.text = "⌛ Формирование файла..."
    self.btn_download_report.enabled = False

    try:
      # 3. Делаем RPC-вызов нашей новой серверной функции
      report_media = anvil.server.call('export_admin_report_csv', start_str, end_str)

      # 4. Скачиваем файл в браузер админа
      anvil.media.download(report_media)

    except Exception as e:
      alert(f"Не удалось выгрузить отчет: {str(e)}")

    finally:
      # Возвращаем кнопку в исходное состояние
      self.btn_download_report.text = "📥 СКАЧАТЬ ОТЧЕТ ПО ЗАРЯДКАМ (CSV)"
      self.btn_download_report.enabled = True
