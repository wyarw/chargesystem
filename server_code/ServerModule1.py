import anvil.secrets
import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.server


@anvil.server.callable(require_user=True)
def get_users():
  userrole = anvil.users.get_user()['role']
  if userrole == "Admin":
    return app_tables.users.search()