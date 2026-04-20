import azure.functions as func
from routes.log_meal import app as log_meal
from routes.users import app as users

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

app.register_blueprint(log_meal)
app.register_blueprint(users)