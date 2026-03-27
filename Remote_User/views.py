from django.db.models import Count, Q
from django.shortcuts import render, redirect
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

from Remote_User.models import ClientRegister_Model, fraud_detection


# -------------------- BASIC PAGES -------------------- #

def index(request):
    return render(request, 'RUser/index.html')


def login(request):
    if request.method == "POST" and 'submit1' in request.POST:
        username = request.POST.get('username')
        password = request.POST.get('password')
        try:
            enter = ClientRegister_Model.objects.get(username=username, password=password)
            request.session["userid"] = enter.id
            return redirect('ViewYourProfile')
        except ClientRegister_Model.DoesNotExist:
            pass
    return render(request, 'RUser/login.html')


def Register1(request):
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        phoneno = request.POST.get('phoneno')
        country = request.POST.get('country')
        state = request.POST.get('state')
        city = request.POST.get('city')
        address = request.POST.get('address')
        gender = request.POST.get('gender')

        ClientRegister_Model.objects.create(
            username=username, email=email, password=password, phoneno=phoneno,
            country=country, state=state, city=city, address=address, gender=gender
        )

        return render(request, 'RUser/Register1.html', {'object': "Registered Successfully"})

    return render(request, 'RUser/Register1.html')


def ViewYourProfile(request):
    userid = request.session.get('userid')
    if not userid:
        return redirect('login')
    obj = ClientRegister_Model.objects.get(id=userid)
    return render(request, 'RUser/ViewYourProfile.html', {'object': obj})


# -------------------- FRAUD PREDICTION -------------------- #

def Predict_Fraud_Detection_Type(request):
    if request.method == "POST":

        Order_ID = request.POST.get('Order_ID')
        PDate = request.POST.get('PDate')
        Status = request.POST.get('Status')
        Fulfilment = request.POST.get('Fulfilment')
        Sales_Channel = request.POST.get('Sales_Channel')
        ship_service_level = request.POST.get('ship_service_level')
        Category = request.POST.get('Category')
        PSize = request.POST.get('PSize')
        currency = request.POST.get('currency')
        payment_by = request.POST.get('payment_by')
        ship_city = request.POST.get('ship_city')
        ship_state = request.POST.get('ship_state')

        df = pd.read_csv('Datasets.csv')
        df['Label'] = df['Label'].astype(int)

        features = df[
            ['Order_ID','Status','Fulfilment','Sales_Channel','ship_service_level',
             'Category','PSize','payment_by','ship_city','ship_state','currency']
        ].astype(str).agg(' '.join, axis=1)

        y = df['Label']

        cv = TfidfVectorizer(ngram_range=(1,2), max_features=8000)
        X = cv.fit_transform(features)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        model = RandomForestClassifier(
            n_estimators=300,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1
        )
        model.fit(X_train, y_train)

        y_pred = model.predict(X_test)
        acc = accuracy_score(y_test, y_pred) * 100
        print("MODEL ACCURACY:", acc)
        print("CONFUSION MATRIX:\n", confusion_matrix(y_test, y_pred))
        print("CLASSIFICATION REPORT:\n", classification_report(y_test, y_pred))

        input_text = " ".join([
            str(Order_ID), str(Status), str(Fulfilment), str(Sales_Channel),
            str(ship_service_level), str(Category), str(PSize),
            str(payment_by), str(ship_city), str(ship_state), str(currency)
        ])

        vector1 = cv.transform([input_text])
        prediction = model.predict(vector1)[0]

        if prediction == 1:
            val = 'Fraud Found in ECommerce Transaction'
        else:
            val = 'No Fraud Found in ECommerce Transaction'

        fraud_detection.objects.create(
            Order_ID=Order_ID,
            PDate=PDate,
            Status=Status,
            Fulfilment=Fulfilment,
            Sales_Channel=Sales_Channel,
            ship_service_level=ship_service_level,
            Category=Category,
            PSize=PSize,
            currency=currency,
            payment_by=payment_by,
            ship_city=ship_city,
            ship_state=ship_state,
            Prediction=val
        )

        return render(request, 'RUser/Predict_Fraud_Detection_Type.html', {'objs': val, 'acc': acc})

    return render(request, 'RUser/Predict_Fraud_Detection_Type.html')