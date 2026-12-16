from django import forms
from .models import Inquiry
class InquiryForm(forms.ModelForm):
    website = forms.CharField(required=False,widget=forms.TextInput(attrs={'tabindex':'-1','autocomplete':'off'}))
    class Meta:
        model = Inquiry
        fields = ['name','email','service','message']
        widgets = {'message':forms.Textarea(attrs={'rows':3,'maxlength':2000})}
    def clean_website(self):
        if self.cleaned_data['website']:
            raise forms.ValidationError('Unable to submit this inquiry.')
        return ''


class ContactForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={'tabindex': '-1', 'autocomplete': 'off'}))

    class Meta:
        model = Inquiry
        fields = ['name', 'email', 'phone', 'subject', 'message']
        labels = {'name': 'Full name', 'email': 'Email address', 'phone': 'Phone number', 'subject': 'Subject', 'message': 'Message'}
        widgets = {'name': forms.TextInput(attrs={'autocomplete': 'name'}),
                   'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
                   'phone': forms.TextInput(attrs={'autocomplete': 'tel'}),
                   'message': forms.Textarea(attrs={'rows': 3, 'maxlength': 2000})}

    def clean_website(self):
        if self.cleaned_data['website']:
            raise forms.ValidationError('Unable to submit this message.')
        return ''

    def clean_message(self):
        value = self.cleaned_data['message'].strip()
        if len(value) < 10:
            raise forms.ValidationError('Please enter at least 10 characters.')
        return value

    def clean_phone(self):
        value = self.cleaned_data['phone'].strip()
        if value and (len(value) > 40 or not all(c.isdigit() or c in ' +()-' for c in value)):
            raise forms.ValidationError('Enter a valid phone number.')
        return value
