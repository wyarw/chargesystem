from ._anvil_designer import StatisticTemplate
from anvil import *
import anvil.server
import anvil.users

class Statistic(StatisticTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    
    try:
      # 1. Запрашиваем данные с сервера
      stat = anvil.server.call('get_statistic_for_current_user')
      
      # 2. Считаем общую сумму кВт
      numbers = [float(v['kwt']) for v in stat]
      total = sum(numbers)
      self.sum = f"{total:.2f}"  # Округляем до 2 знаков после запятой
      self.label_1.text = f"Статистика за этот месяц. Итого: {self.sum} кВт."
      
      # 3. Динамически управляем колонками для Админа
      # Проверяем роль текущего пользователя
      current_user = anvil.users.get_user()
      is_admin = current_user and current_user['role'] == 'Admin'
      
      # Предположим, у вас в Data Grid три колонки: Дата, кВт, Пользователь.
      # Мы можем управлять видимостью последней колонки:
      # (Убедитесь, что в дизайнере Anvil у вашего Data Grid включены авто-колонки 
      # или настроена колонка для ключа 'user')
      
      # 4. Передаем данные в список строк
      self.repeating_panel_1.items = stat
      
    except Exception as e:
      alert(f"Ошибка загрузки истории: {e}")

