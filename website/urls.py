from django.urls import path
from . import views
urlpatterns = [path('',views.home,name='home'),path('inquire/',views.inquire,name='inquire'),path('thanks/',views.thanks,name='thanks'),path('healthz/',views.health,name='health'),path('brand-media/<str:kind>/', views.brand_media, name='brand_media'),path('contact/', views.contact_modal, name='contact_modal'),path('contact/submit/', views.contact_submit, name='contact_submit')]
