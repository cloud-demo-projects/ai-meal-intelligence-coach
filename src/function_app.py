import azure.functions as func
from routes.api_log_meal import app as api_log_meal
from routes.api_users import app as api_users

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

app.register_blueprint(api_log_meal)
app.register_blueprint(api_users)