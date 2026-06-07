from django.contrib import admin
from django.urls import path,include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from pages import views


urlpatterns = [
    # Administration Django
    path('admin/', admin.site.urls),
    
    # Pages de base
    path('', views.home, name='home'),
    path('marketplace/', views.marketplace, name='marketplace'),
    path('entreprise/', views.entreprise, name='entreprise'),
    path('auth-choix/', views.auth_choix_view, name='auth_choix'),
    path('service/', views.service, name='service'),
    path('a-propos/', views.a_propos, name='a_propos'),
    
    # Authentification des entreprises
    path('inscription/', views.inscription_entreprise, name='inscription'),
    path('connexion/', views.connexion_entreprise, name='connexion'),
    
    # 1. Garde la liste des entreprises (ton ancienne fonctionnalité)
    path('secteur/<str:slug_categorie>/', views.liste_entreprises_par_categorie, name='entreprises_par_cat'),
    
    # 2. Ajoute la liste des produits (ta nouvelle fonctionnalité)
    # On utilise "boutique/" pour que Django fasse la différence
    path('boutique/<str:slug_categorie>/', views.produits_par_cat, name='produits_par_cat'),
    path('produit/<int:product_id>/', views.detail_produit, name='detail_produit'),
    path('ajouter/<int:product_id>/', views.ajouter_au_panier, name='ajouter_au_panier'),
    path('mon-panier/', views.voir_panier, name='voir_panier'),
    path('vider-panier/', views.vider_panier, name='vider_panier'),
    path('dashboard/', views.tableau_bord, name='tableau_bord'),
    path('logout/', auth_views.LogoutView.as_view(next_page='connexion'), name='logout'),
    path('ajouter-produit/', views.ajouter_produit, name='ajouter_produit'),
    path('mes-produits/', views.liste_produits, name='liste_produits'),
    path('modifier-produit/<int:pk>/', views.modifier_produit, name='modifier_produit'),
    path('supprimer-produit/<int:pk>/', views.supprimer_produit, name='supprimer_produit'),
    path('commandes/', views.liste_commandes, name='liste_commandes'),
    path('valider-commande/<int:pk>/', views.changer_statut_commande, name='valider_commande'),
    path('commander-directement/<int:product_id>/', views.finaliser_commande_directe, name='finaliser_commande'),
    path('commande-confirmee/<int:product_id>/', views.confirmation_commande, name='confirmation_commande'),
    path('panier/valider/', views.valider_panier, name='valider_panier'),
    path('inscription-visiteur/', views.inscription_visiteur, name='inscription_visiteur'),
    path('connexion-visiteur/', views.connexion_visiteur, name='connexion_visiteur'),
    path('inscription-reussie/', views.confirmation_inscription_visiteur, name='confirmation_inscription_visiteur'),
    path('mon-espace-visiteur/', views.tableau_bord_visiteur, name='tableau_bord_visiteur'),
    path('deconnexion-visiteur/', views.deconnexion_visiteur, name='deconnexion_visiteur'),
    # Dans config/urls.py, ajoute ces lignes dans urlpatterns :

    path('notifications/lire-toutes/', views.marquer_notifications_lues,    name='notifs_lire_toutes'),
    path('notifications/lire/<int:notif_id>/', views.marquer_une_notification_lue, name='notif_lire_une'),
    path('api/notifications/',          views.api_notifications,             name='api_notifications'),
    path('faq/',                        views.faq,                           name='faq'),
    path('actualites/',                 views.actualites,                    name='actualites'),
    path('contact-faq/', views.contact_faq, name='contact_faq'),
    path('mon-profil/', views.modifier_profil_entreprise, name='modifier_profil_entreprise'),
]

# Commande cruciale pour afficher les photos des produits en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)