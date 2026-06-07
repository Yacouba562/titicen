from django.contrib import admin
from .models import Entreprise
from .models import Product,Commande
from .models import Notification
@admin.register(Entreprise)
class EntrepriseAdmin(admin.ModelAdmin):
    list_display = ('nom', 'categorie', 'email', 'telephone')
    search_fields = ('nom', 'categorie')
admin.site.register(Product)
admin.site.register(Commande)

admin.site.register(Notification)