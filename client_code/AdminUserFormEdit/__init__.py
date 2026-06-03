from ._anvil_designer import AdminUserFormEditTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class AdminUserFormEdit(AdminUserFormEditTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
    self.roles = ["Admin","VIP","user"]
    self.drop_down_role.items = self.roles

    # Any code you write here will run before the form opens.
