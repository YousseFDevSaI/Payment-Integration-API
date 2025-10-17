from django.shortcuts import render,redirect
from rest_framework.views import APIView
from rest_framework.response import Response
from datetime import datetime
import requests
import hmac
import hashlib
import base64
import pyodbc
from OMNI_PAY.serializer import *

def Get_token(account):
        try:
            connection = pyodbc.connect('DRIVER={ODBC Driver 17 for SQL Server};SERVER=' +
                                                '172.16.16.13' + ';DATABASE=' + 'PayMobTokens' + ';UID=' + 'hassan'+ ';PWD=' + 'Eslsca1234')
            cursor = connection.cursor()

            cursor.execute("SELECT AccountName,Token FROM dbo.Tokens where AccountName = ?",account)
            res = cursor.fetchone()
            token = res[1]
            cursor.close()
            connection.close()
            return token
        except Exception as e:
            return "ERROR"

def get_PayMob_token(API_KEY):
    try:
        H = {"Content-Type":"application/json"}
        data={"api_key": API_KEY}
        response = requests.post(f'https://accept.paymob.com/api/auth/tokens',json=data,headers=H)
        t = response.json()['token']
        return t
    except:
         return "ERROR"

def add_token_to_database(paymobAccount,token):
    try:
        connection = pyodbc.connect('DRIVER={ODBC Driver 17 for SQL Server};SERVER=' +
                                            '172.16.16.13' + ';DATABASE=' + 'PayMobTokens' + ';UID=' + 'hassan'+ ';PWD=' + 'Eslsca1234')
        cursor = connection.cursor()

        cursor.execute("INSERT INTO dbo.Tokens (AccountName,Token) values(?,?)",paymobAccount,token)
        cursor.commit()
        cursor.close()
        connection.close()
    except Exception as e:
        pass

def DELE_token_From_database(account):
    try:
        connection = pyodbc.connect('DRIVER={ODBC Driver 17 for SQL Server};SERVER=' +
                                            '172.16.16.13' + ';DATABASE=' + 'PayMobTokens' + ';UID=' + 'hassan'+ ';PWD=' + 'Eslsca1234')
        cursor = connection.cursor()

        cursor.execute("DELETE FROM dbo.Tokens where AccountName = ?",account)
        cursor.commit()
        cursor.close()
        connection.close()
    except Exception as e:
        pass
    
def SendEmail(MID,TID,Stat,order):
    #Send Email
    body = {
    "AppName": "Online Payment",
    "Template": "Online Payment Template",
    "Receiver": order.Email,
    "Details": {
        "stat" : Stat ,
    "Mid" : MID,
    "Tid" : TID,
    "Fname" : order.Fname,
    "Amount": order.Amount
        }
    }
    
    try:
        authToken = requests.post(url = "https://ens.eslsca.edu.eg/" + "auth/start-session/").json()
        headers = {"Content-Type": "application/json", "Authorization" : "Token " + authToken["Token"]}
        requests.post(url = "https://ens.eslsca.edu.eg/" + "mail/send-mail/", headers = headers, json = body)
        requests.delete(url = "https://ens.eslsca.edu.eg/" + "auth/stop-session/")
    except:
        return

def Get_EMS_Order_Details(OrderID,Org,event):
    Header={"Authorization":"Token s0llc98lm3l6csvjat853lk9a5op8gcpexrtzu5h3zepo9hec9hce9zfy1fim7zw"}
    response = requests.get(f'https://ticketing.eslsca.edu.eg/api/v1/organizers/{Org}/events/{event}/orders/{OrderID}',headers=Header)
    E = response.json()['email']
    P = response.json()['phone']
    T = response.json()['total']
    N = response.json()['positions'][0]['attendee_name']
    return E,P,T,N

def EMS_Mark_Paid(org,event,order):
    Header={"Authorization":"Token s0llc98lm3l6csvjat853lk9a5op8gcpexrtzu5h3zepo9hec9hce9zfy1fim7zw"}
    body={"send_email": True}
    response = requests.post(f'https://ticketing.eslsca.edu.eg/api/v1/organizers/{org}/events/{event}/orders/{order}/mark_paid/',headers=Header,json=body)

# Create your views here.
class CreatePayment(APIView):
    def post(self, request, *args, **kwargs):
        MID = request.data["MID"]
        E = request.data['email']
        P = request.data['phone']
        T = request.data['amount']
        N = request.data['name']
        ApplictionName = request.data['AppName']

        app = Application.objects.filter(name=ApplictionName).first()
        if app != None:
            try:
                H = {"Content-Type":"application/json"}
                Token = Get_token(app.integration.paymobAccount.name)
                
                if Token == 'ERROR':
                    raise Exception("Cant Get token from db")
            
                data={"auth_token":Token,"delivery_needed": "false","amount_cents": int(float(T))*100,"currency": app.integration.Currncy,"merchant_order_id": int(app.code+str(MID)),"items": []}
                response = requests.post(f'https://accept.paymob.com/api/ecommerce/orders',json=data,headers=H)
                PID = response.json()['id']
                
                OR = Transaction.objects.create(MerchantID = int(app.code+str(MID)),PayID=PID,Fname=N,Phone=P,Email=E,Stat=False,PaymentToken= None,Amount=T,application=app)
                OR.save()
                return Response({"Message":"Order Created","MID":app.code+str(MID)}, status=200)
                
            except Exception as e:
                try:
                    Token = get_PayMob_token(app.integration.paymobAccount.APIKey)
                    DELE_token_From_database(app.integration.paymobAccount.name)
                    add_token_to_database(app.integration.paymobAccount.name,Token)
                    data={"auth_token":Token,"delivery_needed": "false","amount_cents": int(float(T))*100,"currency": app.integration.Currncy,"merchant_order_id": int(app.code+str(MID)),"items": []}
                    response = requests.post(f'https://accept.paymob.com/api/ecommerce/orders',json=data,headers=H)
                    PID = response.json()['id']
                    
                    OR = Transaction.objects.create(MerchantID = int(app.code+str(MID)),PayID=PID,Fname=N,Phone=P,Email=E,Stat=False,PaymentToken= None,Amount=T,application=app)
                    OR.save()
                    return Response({"Message":"Order Created","MID":app.code+str(MID)}, status=200)
                except:
                    return Response({"Message":"Error Happend While Creating Payment Recored Please Try again!!!"}, status=400)
        else:
            return Response({"Message":"No Application Found with That Name"}, status=400)


class EMSPayment(APIView):
    def post(self, request, *args, **kwargs):
        OrderID = request.data["code"]
        Org = request.data["organizer"]
        event = request.data["event"]   
        E,P,T,N= Get_EMS_Order_Details(OrderID,Org,event)   
        current_datetime = datetime.now()
        datetime_integer = int(current_datetime.strftime('%Y%m%d%H%M%S'))
        MID = datetime_integer
        ApplictionName = 'Ticketing System' 
        
        app = Application.objects.filter(name=ApplictionName).first()
        if app != None:
            try:
                H = {"Content-Type":"application/json"}
                Token = Get_token(app.integration.paymobAccount.name)
                
                if Token == 'ERROR':
                    raise Exception("Cant Get token from db")
            
                data={"auth_token":Token,"delivery_needed": "false","amount_cents": int(float(T))*100,"currency": app.integration.Currncy,"merchant_order_id": int(app.code+str(MID)),"items": []}
                response = requests.post(f'https://accept.paymob.com/api/ecommerce/orders',json=data,headers=H)
                PID = response.json()['id']
                newMID = int(app.code+str(MID))
                OR = Transaction.objects.create(MerchantID = int(app.code+str(MID)),PayID=PID,Fname=OrderID,Phone=Org+":"+event,Email=E,Stat=False,PaymentToken= None,Amount=T,application=app)
                OR.save()
                
                #------------------------------------------------------------
                newMID
                if app != None:
                    try:
                        H = {"Content-Type":"application/json"}
                        Token = Get_token(app.integration.paymobAccount.name)
                        Trans = Transaction.objects.filter(MerchantID = int(str(newMID)),application__name=app.name).first()
                        PID = Trans.PayID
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
                        "currency": app.integration.Currncy, 
                        "integration_id": app.integration.Int_ID,
                        "lock_order_when_paid": "true"
                        }
                        response = requests.post(f'https://accept.paymob.com/api/acceptance/payment_keys',json=data,headers=H)
                        PAY = response.json()['token']
                        Trans.PaymentToken = PAY
                        Trans.save()
                        return Response({"Message":"Payment Created"}, status=200)
                    except:
                        try:
                            Token = get_PayMob_token(app.integration.paymobAccount.APIKey)
                            DELE_token_From_database(app.integration.paymobAccount.name)
                            add_token_to_database(app.integration.paymobAccount.name,Token)
                            response = requests.post(f'https://accept.paymob.com/api/acceptance/payment_keys',json=data,headers=H)
                            PAY = response.json()['token']
                            Trans.PaymentToken = PAY
                            Trans.save()
                            return Response({"Message":"Payment Created"}, status=200)
                        except:
                            return Response({"Message":"Error Happend While Creating Payment Token Please Try again!!!"}, status=400)
                else:
                    return Response({"Message":"No Application FOund with That Name"}, status=400)
                #-----------------------------------------------------------------
                
                return Response({"Message":"Order Created","MID":app.code+str(MID)}, status=200)
                
            except Exception as e:
                try:
                    Token = get_PayMob_token(app.integration.paymobAccount.APIKey)
                    DELE_token_From_database(app.integration.paymobAccount.name)
                    add_token_to_database(app.integration.paymobAccount.name,Token)
                    data={"auth_token":Token,"delivery_needed": "false","amount_cents": int(float(T))*100,"currency": app.integration.Currncy,"merchant_order_id": int(app.code+str(MID)),"items": []}
                    response = requests.post(f'https://accept.paymob.com/api/ecommerce/orders',json=data,headers=H)
                    PID = response.json()['id']
                    newMID = int(app.code+str(MID))
                    OR = Transaction.objects.create(MerchantID = int(app.code+str(MID)),PayID=PID,Fname=OrderID,Phone=Org+":"+event,Email=E,Stat=False,PaymentToken= None,Amount=T,application=app)
                    OR.save()
                    #------------------------------------------------------------
                    newMID
                    if app != None:
                        try:
                            H = {"Content-Type":"application/json"}
                            Token = Get_token(app.integration.paymobAccount.name)
                            Trans = Transaction.objects.filter(MerchantID = int(str(newMID)),application__name=app.name).first()
                            PID = Trans.PayID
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
                            "currency": app.integration.Currncy, 
                            "integration_id": app.integration.Int_ID,
                            "lock_order_when_paid": "true"
                            }
                            response = requests.post(f'https://accept.paymob.com/api/acceptance/payment_keys',json=data,headers=H)
                            PAY = response.json()['token']
                            Trans.PaymentToken = PAY
                            Trans.save()
                            return Response({"Message":"Payment Created"}, status=200)
                        except:
                            try:
                                Token = get_PayMob_token(app.integration.paymobAccount.APIKey)
                                DELE_token_From_database(app.integration.paymobAccount.name)
                                add_token_to_database(app.integration.paymobAccount.name,Token)
                                response = requests.post(f'https://accept.paymob.com/api/acceptance/payment_keys',json=data,headers=H)
                                PAY = response.json()['token']
                                Trans.PaymentToken = PAY
                                Trans.save()
                                return Response({"Message":"Payment Created"}, status=200)
                            except:
                                return Response({"Message":"Error Happend While Creating Payment Token Please Try again!!!"}, status=400)
                    else:
                        return Response({"Message":"No Application FOund with That Name"}, status=400)
                    #-----------------------------------------------------------------
                    return Response({"Message":"Order Created","MID":app.code+str(MID)}, status=200)
                except:
                    return Response({"Message":"Error Happend While Creating Payment Recored Please Try again!!!"}, status=400)
        else:
            return Response({"Message":"No Application Found with That Name"}, status=400)

class DoPayment(APIView):
    def post(self, request, *args, **kwargs):
        MID = request.data["MID"]
        E = request.data['email']
        P = request.data['phone']
        T = request.data['amount']
        N = request.data['name']
        ApplictionName = request.data['AppName']
        app = Application.objects.filter(name=ApplictionName).first()
        if app != None:
            try:
                H = {"Content-Type":"application/json"}
                Token = Get_token(app.integration.paymobAccount.name)
                Trans = Transaction.objects.filter(MerchantID = int(str(MID)),application__name=app.name).first()
                PID = Trans.PayID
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
                "currency": app.integration.Currncy, 
                "integration_id": app.integration.Int_ID,
                "lock_order_when_paid": "true"
                }
                response = requests.post(f'https://accept.paymob.com/api/acceptance/payment_keys',json=data,headers=H)
                PAY = response.json()['token']
                Trans.PaymentToken = PAY
                Trans.save()
                return Response({"Message":"Payment Created"}, status=200)
            except:
                try:
                    Token = get_PayMob_token(app.integration.paymobAccount.APIKey)
                    DELE_token_From_database(app.integration.paymobAccount.name)
                    add_token_to_database(app.integration.paymobAccount.name,Token)
                    response = requests.post(f'https://accept.paymob.com/api/acceptance/payment_keys',json=data,headers=H)
                    PAY = response.json()['token']
                    Trans.PaymentToken = PAY
                    Trans.save()
                    return Response({"Message":"Payment Created"}, status=200)
                except:
                    return Response({"Message":"Error Happend While Creating Payment Token Please Try again!!!"}, status=400)
        else:
            return Response({"Message":"No Application FOund with That Name"}, status=400)
        

class EMSPaymentPage(APIView):
    def get(self, request, *args, **kwargs):
        orderid = request.query_params.get('order')
        org = request.query_params.get('org')
        event = request.query_params.get('event')
        appName = 'Ticketing System' 
        app = Application.objects.filter(name=appName).first()
        transaction = Transaction.objects.filter(Fname=orderid).first()
        Token = transaction.PaymentToken
        fram = transaction.application.integration.paymobAccount.Iframe
        if Token != None:
            return redirect(f"https://accept.paymob.com/api/acceptance/iframes/{fram}?payment_token={Token}")
        else:
            return redirect(transaction.application.Furl)

class PaymentPage(APIView):
    def get(self, request, *args, **kwargs):
        MID = request.GET.get('mid')
        appName = request.GET.get('app')
        app = Application.objects.filter(name=appName).first()
        transaction = Transaction.objects.filter(MerchantID = int(str(MID)),application__name=appName).first()
        Token = transaction.PaymentToken
        fram = transaction.application.integration.paymobAccount.Iframe
        if Token != None:
            return redirect(f"https://accept.paymob.com/api/acceptance/iframes/{fram}?payment_token={Token}")
        else:
            return redirect(transaction.application.Furl)
    



class PaymentSuccsessPage(APIView):
    def get(self, request, *args, **kwargs):
        Stat = request.GET.get('success')
        MID = request.GET.get('merchant_order_id')
        TID = request.GET.get('id')
        url = ""
        if Stat == "true":
            Stat = "Payment Success"
            order = Transaction.objects.filter(MerchantID = MID).first()
            url = order.application.Furl
            order.Stat=True
            order.save()
            order.refresh_from_db()
            SendEmail(MID,TID,Stat,order)
            

        else:
            Stat = "Payment Fail"
            order = Transaction.objects.filter(MerchantID = MID).first()
            order.Stat=False
            url = order.application.Furl
            order.save()
       
        return render(request, 'paymentsuccsess.html',{"Stat":Stat,"MID":MID,'TID':TID,"URL":url})
    


class PaymentSuccsess(APIView):
    def post(self, request, *args, **kwargs):
        amount_cents = request.data["obj"].get("amount_cents")
        created_at = request.data["obj"].get("created_at")
        currency = request.data["obj"].get("currency")
        error_occured = request.data["obj"].get("error_occured")
        has_parent_transaction = request.data["obj"].get("has_parent_transaction")
        id = request.data["obj"]["id"]
        
        integration_id = request.data["obj"].get("integration_id")
        is_3d_secure = request.data["obj"].get("is_3d_secure")
        is_auth = request.data["obj"].get("is_auth")
        is_capture = request.data["obj"].get("is_capture")
        is_refunded = request.data["obj"].get("is_refunded")
        is_standalone_payment = request.data["obj"].get("is_standalone_payment")
        is_voided = request.data["obj"].get("is_voided")
        orderid = request.data["obj"]["order"]["id"]
        owner = request.data["obj"]["owner"]
        pending = request.data["obj"]["pending"]
        source_datapan = request.data["obj"]["source_data"]["pan"]
        source_datasub_type = request.data["obj"]["source_data"]["sub_type"]
        source_datatype = request.data["obj"]["source_data"]["type"]
        success = request.data["obj"]["success"]
        string = str(amount_cents)+str(created_at)+str(currency)+str(error_occured).lower()+str(has_parent_transaction).lower()+str(id)+str(integration_id)+str(is_3d_secure).lower()+str(is_auth).lower()+str(is_capture).lower()+str(is_refunded).lower()+str(is_standalone_payment).lower()+str(is_voided).lower()+str(orderid)+str(owner)+str(pending).lower()+str(source_datapan)+str(source_datasub_type)+str(source_datatype)+str(success).lower()
        MID = request.data["obj"]["order"]["merchant_order_id"]
        URL = Transaction.objects.filter(MerchantID = MID).first().application.Burl
        hmac_val = Transaction.objects.filter(MerchantID = MID).first().application.integration.paymobAccount.HMAC
        hmac_value = hmac.new(b""+hmac_val.encode("utf-8"), string.encode("utf-8"), hashlib.sha512).hexdigest()
        print(string)
        sec = request.query_params.get('hmac')
        if hmac_value == sec:
            
            order = Transaction.objects.filter(MerchantID = MID).first()
            if MID[0] == "3":
                org,event = order.Phone.split(":")
                orderid = order.Fname
                if success:
                    EMS_Mark_Paid(org,event,orderid)
            Header={"Content-Type":"application/json"}
            body={"MID": MID,"STAT":success}
            response = requests.post(URL,headers=Header,json=body)
            print(f"Logging the response of the fallback URL for the MID {order.MerchantID} response code: {response.status_code} response json: {response.json()}") 

            return Response({"Message":"Order sent"}, status=200)
        
        else:
            return Response({"Message":"Order Not sent"}, status=401)