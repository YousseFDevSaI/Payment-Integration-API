from rest_framework import serializers
from .models import * 


class PaymobAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymobAccount
        fields = '__all__'



class IntegrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Integration
        fields = '__all__'



class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = '__all__'



class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'