"""vinci1it2000/schedula: find the Stripe customer of a user, the first step of every checkout."""
import os

import flask
import stripe

from schedula.utils.form.server.credits import user2stripe_customer
from schedula.utils.form.server.security import User

stripe.api_base = os.environ["SERVICE_URL"]  # the project has no option for the address
app = flask.Flask("a")
app.config["STRIPE_SECRET_KEY"] = "x"
with app.app_context():
    print(user2stripe_customer(User(id=1, email="a@example.com", firstname="a", lastname="b")).id)
