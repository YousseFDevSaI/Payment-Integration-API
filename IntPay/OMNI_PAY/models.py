from django.db import models

class PaymobAccount(models.Model):
    name = models.CharField(max_length=255)
    APIKey = models.CharField(max_length=2000)
    HMAC = models.CharField(max_length=255)
    Iframe = models.CharField(max_length=255)

    def __str__(self):
        return self.name



class Integration(models.Model):
    Int_ID = models.BigIntegerField()
    paymobAccount = models.ForeignKey(PaymobAccount, on_delete=models.CASCADE)
    Currncy = models.CharField(max_length=200)
    def __str__(self):
        return str(self.Int_ID)
    


class Application(models.Model):
    name = models.CharField(max_length=200,unique=True)
    code = models.CharField(max_length=200)
    Furl = models.CharField(max_length=255)
    Burl = models.CharField(max_length=255)
    integration = models.ForeignKey(Integration, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.name
    



class Transaction(models.Model):
    MerchantID = models.BigIntegerField()
    PayID = models.BigIntegerField()
    Fname = models.CharField(max_length=255,)
    Phone = models.CharField(max_length=255)
    Email = models.CharField(max_length=255)
    Stat = models.BooleanField()
    PaymentToken = models.CharField(max_length=1300,null=True)
    Amount = models.CharField(max_length=255)
    application = models.ForeignKey(Application, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return str(self.MerchantID)