from django.shortcuts import render,redirect
from rest_framework.views import APIView
from rest_framework.response import Response
from datetime import datetime
import requests
import hmac
import hashlib
import base64
from EMS.serializer import *

class CreatePayment(APIView):
    def post(self, request, *args, **kwargs):
        OrderID = request.data["code"]
        Org = request.data["organizer"]
        event = request.data["event"]
        Header={"Authorization":"Token s0llc98lm3l6csvjat853lk9a5op8gcpexrtzu5h3zepo9hec9hce9zfy1fim7zw"}
        response = requests.get(f'https://pcapi.eslsca.edu.eg/api/v1/organizers/{Org}/events/{event}/orders/{OrderID}',headers=Header)
        E = response.json()['email']
        P = response.json()['phone']
        T = response.json()['total']
        N = response.json()['positions'][0]['attendee_name']

        H = {"Content-Type":"application/json"}
        data={"api_key": "ZXlKaGJHY2lPaUpJVXpVeE1pSXNJblI1Y0NJNklrcFhWQ0o5LmV5SmpiR0Z6Y3lJNklrMWxjbU5vWVc1MElpd2libUZ0WlNJNkltbHVhWFJwWVd3aUxDSndjbTltYVd4bFgzQnJJam8zTVRVME5UWjkuT1l0eXhMSXEzeHk0TXJuaDZYVUFTZEh5VUlyYUhHM2NlaEV3MTJuRGpXRUlTeTNDLWcyUTV1S3Vfc2hFdmR4RU1TdkJURlQyZ19GWTFYVDhnTWp5eXc="}
        response = requests.post(f'https://accept.paymob.com/api/auth/tokens',json=data,headers=H)
        Token = response.json()['token']

        current_datetime = datetime.now()
        datetime_integer = int(current_datetime.strftime('%Y%m%d%H%M%S'))
        data={"auth_token":Token,"delivery_needed": "false","amount_cents": int(float(T))*100,"currency": "EGP","merchant_order_id": datetime_integer,"items": []}
        response = requests.post(f'https://accept.paymob.com/api/ecommerce/orders',json=data,headers=H)
        PID = response.json()['id']

        data={
        "auth_token": Token,
        "amount_cents": int(float(T))*100, 
        "expiration": 3600, 
        "order_id": str(PID),
        "billing_data": {
            "apartment": "NA", 
            "floor": "NA", 
            "street": "NA", 
            "building": "NA",
            "shipping_method": "NA", 
            "postal_code": "NA", 
            "city": "NA", 
            "country": "NA",
            "state": "NA",
            "email": E, 
            "first_name": N, 
            "phone_number": P, 
            "last_name": "-"
        }, 
        "currency": "EGP", 
        "integration_id": 3515821,
        "lock_order_when_paid": "true"
        }
        response = requests.post(f'https://accept.paymob.com/api/acceptance/payment_keys',json=data,headers=H)
        PAY = response.json()['token']
        OR = Order(OrderID=OrderID,Orgnization=Org,MerchantID=datetime_integer,Event=event,Fname=N,Phone=P,Email=E,Stat=False,PaymentToken=PAY,Amount=T)
        OR.save()
        return Response({"Message":"Order Created"}, status=200)
    

class PaymentPage(APIView):
    def get(self, request, *args, **kwargs):
        orderid = request.query_params.get('order')
        org = request.query_params.get('org')
        event = request.query_params.get('event')
        Token = Order.objects.filter(OrderID=orderid,Orgnization=org,Event=event).first().PaymentToken
        return redirect(f"https://accept.paymob.com/api/acceptance/iframes/739902?payment_token={Token}")
    
class PaymentSuccsessPage(APIView):
    def get(self, request, *args, **kwargs):
        Stat = request.query_params.get('success')
        if Stat == "true":
            Stat = "Payment Success"
        else:
            Stat = "Payment Fail"

        MID = request.query_params.get('merchant_order_id')
        TID = request.query_params.get('id')
        order = Order.objects.filter(MerchantID = MID).first()
        order.Stat=True
        order.save()
        return render(request, 'paymentsuccsess.html',{"Stat":Stat,"MID":MID,'TID':TID})
    
    
class PaymentSuccsess(APIView):
    def post(self, request, *args, **kwargs):
        amount_cents = request.data["obj"]["amount_cents"]
        created_at = request.data["obj"]["created_at"]
        currency = request.data["obj"]["currency"]
        error_occured = request.data["obj"]["error_occured"]
        has_parent_transaction = request.data["obj"]["has_parent_transaction"]
        id = request.data["obj"]["id"]
        integration_id = request.data["obj"]["integration_id"]
        is_3d_secure = request.data["obj"]["is_3d_secure"]
        is_auth = request.data["obj"]["is_auth"]
        is_capture = request.data["obj"]["is_capture"]
        is_refunded = request.data["obj"]["is_refunded"]
        is_standalone_payment = request.data["obj"]["is_standalone_payment"]
        is_voided = request.data["obj"]["is_voided"]
        orderid = request.data["obj"]["order"]["id"]
        owner = request.data["obj"]["owner"]
        pending = request.data["obj"]["pending"]
        source_datapan = request.data["obj"]["source_data"]["pan"]
        source_datasub_type = request.data["obj"]["source_data"]["sub_type"]
        source_datatype = request.data["obj"]["source_data"]["type"]
        success = request.data["obj"]["success"]
        string = str(amount_cents)+str(created_at)+str(currency)+str(error_occured).lower()+str(has_parent_transaction).lower()+str(id)+str(integration_id)+str(is_3d_secure).lower()+str(is_auth).lower()+str(is_capture).lower()+str(is_refunded).lower()+str(is_standalone_payment).lower()+str(is_voided).lower()+str(orderid)+str(owner)+str(pending).lower()+str(source_datapan)+str(source_datasub_type)+str(source_datatype)+str(success).lower()
        hmac_value = hmac.new(b"DBF98B6FA1DCCDE3F7578CEE661F9FDE", string.encode("utf-8"), hashlib.sha512).hexdigest()
        print(string)
        sec = request.query_params.get('hmac')
        if hmac_value == sec:
            MID = request.data["obj"]["order"]["merchant_order_id"]
            order = Order.objects.filter(MerchantID = MID).first()
            Header={"Authorization":"Token s0llc98lm3l6csvjat853lk9a5op8gcpexrtzu5h3zepo9hec9hce9zfy1fim7zw"}
            body={"send_email": True}
            response = requests.post(f'https://pcapi.eslsca.edu.eg/api/v1/organizers/{order.Orgnization}/events/{order.Event}/orders/{order.OrderID}/mark_paid/',headers=Header,json=body)
            return Response({"Message":"Order sent"}, status=200)
        else:
            return Response({"Message":"Order Not sent"}, status=401)
            