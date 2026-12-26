from django.urls import path
from . import views

urlpatterns = [
    # Accueil
    path('', views.accueil, name='accueil'),
    
    # Catalogue
    path('catalogue/', views.catalogue, name='catalogue'),
    
    # Fiche produit
    path('produit/<slug:slug>/', views.produit, name='produit'),
    
    # Services
    path('services/', views.services, name='services'),
    
    # Contact
    path('contact/', views.contact, name='contact'),
]