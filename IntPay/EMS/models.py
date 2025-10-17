from django.db import models

class Order(models.Model):
    OrderID = models.CharField(max_length=255)
    MerchantID = models.BigIntegerField()
    Orgnization = models.CharField(max_length=255)
    Event = models.CharField(max_length=255)
    Fname = models.CharField(max_length=255)
    Phone = models.CharField(max_length=255)
    Email = models.CharField(max_length=255)
    Stat = models.BooleanField()
    PaymentToken = models.CharField(max_length=1300,null=True)
    Amount = models.CharField(max_length=255)
    