import azure.functions as func
from routes.log_meal import app as log_meal
from routes.users import app as users
from routes.glucose import app as glucose
from routes.photo import app as photo

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

app.register_blueprint(log_meal)
app.register_blueprint(users)
app.register_blueprint(glucose)
app.register_blueprint(photo)
