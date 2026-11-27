from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
class RegisterForm(UserCreationForm):
    first_name=forms.CharField(max_length=150,required=True,widget=forms.TextInput(attrs={'placeholder':'Enter your first name'}))
    last_name=forms.CharField(max_length=150,required=True,widget=forms.TextInput(attrs={'placeholder':'Enter your last name'}))
    email=forms.EmailField(required=True,widget=forms.EmailInput(attrs={'placeholder':'you@example.com'}))
    class Meta:
        model=User
        fields=('first_name','last_name','username','email','password1','password2')
        widgets={'username':forms.TextInput(attrs={'placeholder':'Choose a username'})}

