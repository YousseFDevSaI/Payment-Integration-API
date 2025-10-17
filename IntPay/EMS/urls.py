from django.urls import path
from EMS.views import *

urlpatterns = [
    path('createpayment/', CreatePayment.as_view()),
    path('payment/', PaymentPage.as_view()),
    path('paymentsuccsesspage/', PaymentSuccsessPage.as_view()),
    path('paymentsuccsess/', PaymentSuccsess.as_view()),
]