from django.urls import path
from OMNI_PAY.views import *

urlpatterns = [
    path('createpayment/', CreatePayment.as_view()),
    path('dopayment/', DoPayment.as_view()),
    path('paymentpage/', PaymentPage.as_view()),
    path('paymentsuccsesspage/', PaymentSuccsessPage.as_view()),
    path('paymentsuccsess/', PaymentSuccsess.as_view()),
    path('emspayment/', EMSPayment.as_view()),
    path('emspaymentpage/', EMSPaymentPage.as_view()),
]