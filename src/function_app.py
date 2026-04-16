import azure.functions as func
from api_log_meal import app as api_log_meal

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
app.register_blueprint(api_log_meal)