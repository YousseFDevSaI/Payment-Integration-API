from django.contrib import admin
from OMNI_PAY.models import *
# Register your models here.
admin.site.register([PaymobAccount,Integration,Application,Transaction])