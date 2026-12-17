from django.contrib.auth import views as auth
from django.urls import path
from . import api, views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", auth.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("incidents/", views.incidents, name="incidents"),
    path("incidents/<int:pk>/ack/", views.acquitter, name="ack"),
    path("list/", api.Dlist, name="dht-list"),
    path("post/", api.Dhtviews.as_view(), name="dht-create"),
    path("api", api.Dlist),
    path("api/post", api.Dhtviews.as_view()),
    path("latest/", views.latest_json, name="latest_json"),
    path("graph_temp/", views.dashboard, name="graph_temp"),
    path("graph_hum/", views.dashboard, name="graph_hum"),
]
