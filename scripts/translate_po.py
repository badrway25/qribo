"""Apply hand-curated translations to the five locale .po files.

This is *not* autotranslation — every string below was written by a human
reviewer. The script just batches applying them across the five locale files
so we don't have to edit each one individually.

Usage:
    python scripts/translate_po.py

Runs after ``python manage.py makemessages -a``, before ``compilemessages``.
Existing translations that aren't in the dict are preserved, so this is
idempotent and safe to re-run.
"""
from __future__ import annotations

from pathlib import Path

import polib

BASE_DIR = Path(__file__).resolve().parent.parent
LOCALE_DIR = BASE_DIR / "locale"

# ---------------------------------------------------------------------------
# TRANSLATIONS
#
# Structured by msgid. Missing entries in any target language fall back to
# the English msgid (Django's default), which is still better than a
# half-translated string. French is the default UI language, so its coverage
# is the most important.
# ---------------------------------------------------------------------------
# Format: msgid → { "fr": "...", "it": "...", "ar": "...", "es": "..." }
# Empty string in a language = intentionally keep empty (show msgid).
T: dict[str, dict[str, str]] = {
    # ---------- Navigation & top-level ----------
    "Events": {"fr": "Événements", "it": "Eventi", "ar": "الأحداث", "es": "Eventos"},
    "Categories": {"fr": "Catégories", "it": "Categorie", "ar": "الفئات", "es": "Categorías"},
    "Category": {"fr": "Catégorie", "it": "Categoria", "ar": "فئة", "es": "Categoría"},
    "City": {"fr": "Ville", "it": "Città", "ar": "المدينة", "es": "Ciudad"},
    "Provider dashboard": {"fr": "Tableau de bord", "it": "Pannello fornitore", "ar": "لوحة تحكم المزود", "es": "Panel del proveedor"},
    "My listings": {"fr": "Mes annonces", "it": "I miei annunci", "ar": "قوائمي", "es": "Mis anuncios"},
    "My account": {"fr": "Mon compte", "it": "Il mio account", "ar": "حسابي", "es": "Mi cuenta"},
    "Account": {"fr": "Compte", "it": "Account", "ar": "الحساب", "es": "Cuenta"},
    "Search": {"fr": "Rechercher", "it": "Cerca", "ar": "بحث", "es": "Buscar"},
    "Sign up": {"fr": "Créer un compte", "it": "Registrati", "ar": "إنشاء حساب", "es": "Crear cuenta"},
    "Sign out": {"fr": "Se déconnecter", "it": "Disconnetti", "ar": "تسجيل الخروج", "es": "Cerrar sesión"},
    "Browse": {"fr": "Découvrir", "it": "Esplora", "ar": "تصفح", "es": "Explorar"},
    "For providers": {"fr": "Pour les prestataires", "it": "Per i fornitori", "ar": "للمزودين", "es": "Para proveedores"},

    # ---------- Actions ----------
    "Continue": {"fr": "Continuer", "it": "Continua", "ar": "متابعة", "es": "Continuar"},
    "Back": {"fr": "Retour", "it": "Indietro", "ar": "رجوع", "es": "Atrás"},
    "Cancel": {"fr": "Annuler", "it": "Annulla", "ar": "إلغاء", "es": "Cancelar"},
    "Save": {"fr": "Enregistrer", "it": "Salva", "ar": "حفظ", "es": "Guardar"},
    "Save & exit": {"fr": "Enregistrer et quitter", "it": "Salva ed esci", "ar": "حفظ وخروج", "es": "Guardar y salir"},
    "Edit": {"fr": "Modifier", "it": "Modifica", "ar": "تعديل", "es": "Editar"},
    "Delete": {"fr": "Supprimer", "it": "Elimina", "ar": "حذف", "es": "Eliminar"},
    "Submit for review": {"fr": "Soumettre à validation", "it": "Invia per revisione", "ar": "إرسال للمراجعة", "es": "Enviar para revisión"},
    "Close": {"fr": "Fermer", "it": "Chiudi", "ar": "إغلاق", "es": "Cerrar"},
    "Archive": {"fr": "Archiver", "it": "Archivia", "ar": "أرشفة", "es": "Archivar"},
    "New": {"fr": "Nouvelle", "it": "Nuova", "ar": "جديد", "es": "Nueva"},
    "New listing": {"fr": "Nouvelle annonce", "it": "Nuovo annuncio", "ar": "قائمة جديدة", "es": "Nuevo anuncio"},
    "Create listing": {"fr": "Créer une annonce", "it": "Crea annuncio", "ar": "إنشاء قائمة", "es": "Crear anuncio"},
    "Create a listing": {"fr": "Créer une annonce", "it": "Crea un annuncio", "ar": "إنشاء قائمة", "es": "Crear un anuncio"},
    "Manage listings": {"fr": "Gérer mes annonces", "it": "Gestisci annunci", "ar": "إدارة القوائم", "es": "Gestionar anuncios"},
    "View public page": {"fr": "Voir la page publique", "it": "Vedi pagina pubblica", "ar": "عرض الصفحة العامة", "es": "Ver página pública"},
    "View public": {"fr": "Voir public", "it": "Vedi pubblico", "ar": "عرض عام", "es": "Ver público"},
    "View public page": {"fr": "Voir la page publique", "it": "Vedi pagina pubblica", "ar": "عرض الصفحة العامة", "es": "Ver página pública"},
    "View listing": {"fr": "Voir l'annonce", "it": "Vedi annuncio", "ar": "عرض القائمة", "es": "Ver anuncio"},
    "View provider": {"fr": "Voir le prestataire", "it": "Vedi fornitore", "ar": "عرض المزود", "es": "Ver proveedor"},
    "Request a quote": {"fr": "Demander un devis", "it": "Richiedi preventivo", "ar": "طلب عرض أسعار", "es": "Solicitar presupuesto"},
    "Send inquiry": {"fr": "Envoyer une demande", "it": "Invia richiesta", "ar": "إرسال استفسار", "es": "Enviar consulta"},
    "Send a message": {"fr": "Envoyer un message", "it": "Invia un messaggio", "ar": "إرسال رسالة", "es": "Enviar un mensaje"},
    "See all": {"fr": "Tout voir", "it": "Vedi tutto", "ar": "عرض الكل", "es": "Ver todo"},
    "See all events": {"fr": "Voir tous les événements", "it": "Tutti gli eventi", "ar": "عرض كل الأحداث", "es": "Ver todos los eventos"},
    "See all categories": {"fr": "Voir toutes les catégories", "it": "Tutte le categorie", "ar": "عرض كل الفئات", "es": "Ver todas las categorías"},
    "Open inbox": {"fr": "Ouvrir la boîte de réception", "it": "Apri posta", "ar": "فتح البريد", "es": "Abrir bandeja"},
    "Open quote inbox": {"fr": "Ouvrir les devis", "it": "Apri richieste preventivo", "ar": "فتح طلبات الأسعار", "es": "Abrir presupuestos"},
    "View reviews": {"fr": "Voir les avis", "it": "Vedi recensioni", "ar": "عرض المراجعات", "es": "Ver reseñas"},
    "Write a review": {"fr": "Écrire un avis", "it": "Scrivi una recensione", "ar": "كتابة مراجعة", "es": "Escribir una reseña"},
    "Review submitted": {"fr": "Avis envoyé", "it": "Recensione inviata", "ar": "تم إرسال المراجعة", "es": "Reseña enviada"},
    "Add to favorites": {"fr": "Ajouter aux favoris", "it": "Aggiungi ai preferiti", "ar": "إضافة إلى المفضلة", "es": "Añadir a favoritos"},
    "Remove from favorites": {"fr": "Retirer des favoris", "it": "Rimuovi dai preferiti", "ar": "إزالة من المفضلة", "es": "Quitar de favoritos"},
    "Clear all filters": {"fr": "Effacer tous les filtres", "it": "Rimuovi tutti i filtri", "ar": "مسح كل المرشحات", "es": "Borrar todos los filtros"},
    "Filter further": {"fr": "Affiner la recherche", "it": "Affina la ricerca", "ar": "تصفية أكثر", "es": "Filtrar más"},
    "Filters:": {"fr": "Filtres :", "it": "Filtri:", "ar": "المرشحات:", "es": "Filtros:"},
    "Resume onboarding": {"fr": "Reprendre l'inscription", "it": "Riprendi l'onboarding", "ar": "متابعة التسجيل", "es": "Reanudar incorporación"},
    "Skip — I'll add another later": {"fr": "Passer — j'en ajouterai plus tard", "it": "Salta — aggiungerò in seguito", "ar": "تخطي — سأضيف لاحقًا", "es": "Omitir — añadiré más tarde"},

    # ---------- State chips / statuses ----------
    "Published": {"fr": "Publié", "it": "Pubblicato", "ar": "منشور", "es": "Publicado"},
    "Draft": {"fr": "Brouillon", "it": "Bozza", "ar": "مسودة", "es": "Borrador"},
    "Archived": {"fr": "Archivé", "it": "Archiviato", "ar": "مؤرشف", "es": "Archivado"},
    "Pending review": {"fr": "En attente de validation", "it": "In attesa di revisione", "ar": "في انتظار المراجعة", "es": "Pendiente de revisión"},
    "Approved": {"fr": "Approuvé", "it": "Approvato", "ar": "معتمد", "es": "Aprobado"},
    "Suspended": {"fr": "Suspendu", "it": "Sospeso", "ar": "موقوف", "es": "Suspendido"},
    "New": {"fr": "Nouveau", "it": "Nuovo", "ar": "جديد", "es": "Nuevo"},
    "Read": {"fr": "Lu", "it": "Letto", "ar": "مقروء", "es": "Leído"},
    "Replied": {"fr": "Répondu", "it": "Risposto", "ar": "تم الرد", "es": "Respondido"},
    "Closed": {"fr": "Fermé", "it": "Chiuso", "ar": "مغلق", "es": "Cerrado"},
    "Viewed": {"fr": "Vu", "it": "Visto", "ar": "شوهد", "es": "Visto"},
    "Responded": {"fr": "Traité", "it": "Elaborato", "ar": "معالج", "es": "Procesado"},
    "Hidden": {"fr": "Masqué", "it": "Nascosto", "ar": "مخفي", "es": "Oculto"},

    # ---------- Listing types ----------
    "Products": {"fr": "Produits", "it": "Prodotti", "ar": "منتجات", "es": "Productos"},
    "Services": {"fr": "Services", "it": "Servizi", "ar": "خدمات", "es": "Servicios"},
    "Products & services": {"fr": "Produits et services", "it": "Prodotti e servizi", "ar": "منتجات وخدمات", "es": "Productos y servicios"},
    "Product": {"fr": "Produit", "it": "Prodotto", "ar": "منتج", "es": "Producto"},
    "Service": {"fr": "Service", "it": "Servizio", "ar": "خدمة", "es": "Servicio"},
    "Hybrid": {"fr": "Hybride", "it": "Ibrido", "ar": "هجين", "es": "Híbrido"},

    # ---------- Countries / languages / markets ----------
    "Belgium": {"fr": "Belgique", "it": "Belgio", "ar": "بلجيكا", "es": "Bélgica"},
    "France": {"fr": "France", "it": "Francia", "ar": "فرنسا", "es": "Francia"},
    "Italy": {"fr": "Italie", "it": "Italia", "ar": "إيطاليا", "es": "Italia"},
    "French": {"fr": "Français", "it": "Francese", "ar": "الفرنسية", "es": "Francés"},
    "Dutch": {"fr": "Néerlandais", "it": "Olandese", "ar": "الهولندية", "es": "Neerlandés"},
    "English": {"fr": "Anglais", "it": "Inglese", "ar": "الإنجليزية", "es": "Inglés"},
    "Arabic": {"fr": "Arabe", "it": "Arabo", "ar": "العربية", "es": "Árabe"},
    "Italian": {"fr": "Italien", "it": "Italiano", "ar": "الإيطالية", "es": "Italiano"},
    "Spanish": {"fr": "Espagnol", "it": "Spagnolo", "ar": "الإسبانية", "es": "Español"},
    "Country of operation": {"fr": "Pays d'exercice", "it": "Paese di attività", "ar": "بلد النشاط", "es": "País de operación"},
    "Launch market": {"fr": "Marché de lancement", "it": "Mercato di lancio", "ar": "سوق الإطلاق", "es": "Mercado de lanzamiento"},
    "Local discovery": {"fr": "Découverte locale", "it": "Scoperta locale", "ar": "اكتشاف محلي", "es": "Descubrimiento local"},
    "Browse by city": {"fr": "Parcourir par ville", "it": "Sfoglia per città", "ar": "تصفح حسب المدينة", "es": "Buscar por ciudad"},

    # ---------- Trust / business verification ----------
    "Manually approved": {"fr": "Validé manuellement", "it": "Approvato manualmente", "ar": "معتمد يدويًا", "es": "Aprobado manualmente"},
    "Verified business": {"fr": "Entreprise vérifiée", "it": "Attività verificata", "ar": "نشاط موثق", "es": "Negocio verificado"},
    "Verified provider": {"fr": "Prestataire vérifié", "it": "Fornitore verificato", "ar": "مزود موثق", "es": "Proveedor verificado"},
    "Invoice available": {"fr": "Facture disponible", "it": "Fattura disponibile", "ar": "الفاتورة متاحة", "es": "Factura disponible"},
    "On-site": {"fr": "Sur place", "it": "Sul posto", "ar": "في الموقع", "es": "En el sitio"},
    "On-site service": {"fr": "Service sur place", "it": "Servizio sul posto", "ar": "خدمة في الموقع", "es": "Servicio en el sitio"},
    "Pickup": {"fr": "Retrait", "it": "Ritiro", "ar": "الاستلام", "es": "Recogida"},
    "Delivery": {"fr": "Livraison", "it": "Consegna", "ar": "التوصيل", "es": "Entrega"},
    "How you deliver": {"fr": "Comment vous livrez", "it": "Come consegni", "ar": "طريقة التسليم", "es": "Cómo entregas"},
    "Business verification": {"fr": "Vérification d'entreprise", "it": "Verifica azienda", "ar": "توثيق النشاط", "es": "Verificación del negocio"},
    "Contact": {"fr": "Contact", "it": "Contatto", "ar": "التواصل", "es": "Contacto"},
    "Contact details": {"fr": "Coordonnées", "it": "Dettagli di contatto", "ar": "بيانات التواصل", "es": "Datos de contacto"},
    "Email": {"fr": "Courriel", "it": "Email", "ar": "البريد الإلكتروني", "es": "Correo"},
    "Phone": {"fr": "Téléphone", "it": "Telefono", "ar": "الهاتف", "es": "Teléfono"},
    "WhatsApp": {"fr": "WhatsApp", "it": "WhatsApp", "ar": "واتساب", "es": "WhatsApp"},
    "Instagram": {"fr": "Instagram", "it": "Instagram", "ar": "إنستغرام", "es": "Instagram"},
    "Serves": {"fr": "Zone d'intervention", "it": "Serve", "ar": "يخدم", "es": "Atiende"},

    # ---------- Onboarding wizard ----------
    "Become a provider": {"fr": "Devenir prestataire", "it": "Diventa fornitore", "ar": "كن مزودًا", "es": "Hazte proveedor"},
    "Business basics": {"fr": "L'essentiel de votre activité", "it": "Informazioni di base", "ar": "معلومات النشاط", "es": "Información del negocio"},
    "What you serve": {"fr": "Ce que vous proposez", "it": "Cosa offri", "ar": "ما تقدمه", "es": "Lo que ofreces"},
    "Your first listing": {"fr": "Votre première annonce", "it": "Il tuo primo annuncio", "ar": "قائمتك الأولى", "es": "Tu primer anuncio"},
    "Review & submit": {"fr": "Vérifier et envoyer", "it": "Verifica e invia", "ar": "مراجعة وإرسال", "es": "Revisar y enviar"},
    "Five short steps. You can leave and come back — we'll pick up where you left off.": {
        "fr": "Cinq étapes courtes. Vous pouvez partir et revenir — nous reprendrons où vous en étiez.",
        "it": "Cinque brevi passi. Puoi uscire e tornare — riprenderemo dove hai lasciato.",
        "ar": "خمس خطوات قصيرة. يمكنك المغادرة والعودة — سنستأنف من حيث توقفت.",
        "es": "Cinco pasos cortos. Puedes salir y volver — continuaremos donde lo dejaste.",
    },
    "Events you can support": {"fr": "Événements que vous pouvez couvrir", "it": "Eventi che puoi supportare", "ar": "الأحداث التي يمكنك دعمها", "es": "Eventos que puedes apoyar"},
    "Categories you cover": {"fr": "Catégories que vous couvrez", "it": "Categorie che copri", "ar": "الفئات التي تغطيها", "es": "Categorías que cubres"},
    "Cities or communes you serve": {"fr": "Villes ou communes desservies", "it": "Città o comuni serviti", "ar": "المدن أو البلديات المخدومة", "es": "Ciudades o comunas atendidas"},
    "Languages you speak with customers": {"fr": "Langues parlées avec les clients", "it": "Lingue parlate con i clienti", "ar": "اللغات التي تتحدثها مع العملاء", "es": "Idiomas con los clientes"},
    "Legal form": {"fr": "Forme juridique", "it": "Forma giuridica", "ar": "الشكل القانوني", "es": "Forma jurídica"},
    "company number": {"fr": "numéro d'entreprise", "it": "numero d'impresa", "ar": "رقم الشركة", "es": "número de empresa"},
    "VAT number": {"fr": "Numéro de TVA", "it": "Partita IVA", "ar": "رقم ضريبة القيمة المضافة", "es": "Número de IVA"},
    "invoice available": {"fr": "facture disponible", "it": "fattura disponibile", "ar": "الفاتورة متاحة", "es": "factura disponible"},
    "languages spoken": {"fr": "langues parlées", "it": "lingue parlate", "ar": "اللغات المتحدث بها", "es": "idiomas hablados"},
    "Welcome back": {"fr": "Bon retour", "it": "Bentornato", "ar": "مرحبًا بعودتك", "es": "Bienvenido de nuevo"},
    "Ready to submit": {"fr": "Prêt à envoyer", "it": "Pronto per l'invio", "ar": "جاهز للإرسال", "es": "Listo para enviar"},

    # ---------- Dashboard ----------
    "Published listings": {"fr": "Annonces publiées", "it": "Annunci pubblicati", "ar": "قوائم منشورة", "es": "Anuncios publicados"},
    "Open inquiries": {"fr": "Demandes ouvertes", "it": "Richieste aperte", "ar": "الاستفسارات المفتوحة", "es": "Consultas abiertas"},
    "Quote requests": {"fr": "Demandes de devis", "it": "Richieste preventivo", "ar": "طلبات الأسعار", "es": "Solicitudes de presupuesto"},
    "Average rating": {"fr": "Note moyenne", "it": "Valutazione media", "ar": "متوسط التقييم", "es": "Valoración media"},
    "Status": {"fr": "Statut", "it": "Stato", "ar": "الحالة", "es": "Estado"},
    "Listings": {"fr": "Annonces", "it": "Annunci", "ar": "القوائم", "es": "Anuncios"},
    "Latest inquiries": {"fr": "Dernières demandes", "it": "Ultime richieste", "ar": "أحدث الاستفسارات", "es": "Últimas consultas"},
    "Latest quote requests": {"fr": "Derniers devis demandés", "it": "Ultime richieste preventivo", "ar": "أحدث طلبات الأسعار", "es": "Últimas solicitudes"},
    "Latest reviews": {"fr": "Derniers avis", "it": "Ultime recensioni", "ar": "أحدث المراجعات", "es": "Últimas reseñas"},
    "Profile summary": {"fr": "Résumé du profil", "it": "Riepilogo profilo", "ar": "ملخص الملف", "es": "Resumen del perfil"},
    "Profile completeness": {"fr": "Complétude du profil", "it": "Completezza profilo", "ar": "اكتمال الملف", "es": "Perfil completado"},
    "Business": {"fr": "Entreprise", "it": "Attività", "ar": "النشاط", "es": "Negocio"},
    "Service focus": {"fr": "Domaines de service", "it": "Aree di servizio", "ar": "نطاق الخدمة", "es": "Áreas de servicio"},
    "First listing": {"fr": "Première annonce", "it": "Primo annuncio", "ar": "القائمة الأولى", "es": "Primer anuncio"},
    "Public email": {"fr": "Courriel public", "it": "Email pubblica", "ar": "البريد العام", "es": "Correo público"},
    "Public phone": {"fr": "Téléphone public", "it": "Telefono pubblico", "ar": "الهاتف العام", "es": "Teléfono público"},
    "New and unread": {"fr": "Nouvelles et non lues", "it": "Nuove e non lette", "ar": "جديدة وغير مقروءة", "es": "Nuevas y no leídas"},
    "Awaiting your response": {"fr": "En attente de votre réponse", "it": "In attesa della tua risposta", "ar": "في انتظار الرد", "es": "Esperando tu respuesta"},
    "Awaiting approval": {"fr": "En attente d'approbation", "it": "In attesa di approvazione", "ar": "في انتظار الاعتماد", "es": "Esperando aprobación"},

    # ---------- Reviews ----------
    "Reviews": {"fr": "Avis", "it": "Recensioni", "ar": "المراجعات", "es": "Reseñas"},
    "Review": {"fr": "Avis", "it": "Recensione", "ar": "مراجعة", "es": "Reseña"},
    "No reviews yet": {"fr": "Aucun avis pour l'instant", "it": "Ancora nessuna recensione", "ar": "لا توجد مراجعات بعد", "es": "Sin reseñas aún"},
    "Reviews of this listing": {"fr": "Avis sur cette annonce", "it": "Recensioni dell'annuncio", "ar": "مراجعات هذه القائمة", "es": "Reseñas de este anuncio"},
    "No reviews of this listing yet": {"fr": "Pas encore d'avis sur cette annonce", "it": "Ancora nessuna recensione di questo annuncio", "ar": "لا توجد مراجعات بعد لهذه القائمة", "es": "Aún no hay reseñas de este anuncio"},

    # ---------- Listing / quotes ----------
    "About this listing": {"fr": "À propos de cette annonce", "it": "Informazioni sull'annuncio", "ar": "عن هذه القائمة", "es": "Acerca de este anuncio"},
    "Starting from": {"fr": "À partir de", "it": "A partire da", "ar": "ابتداءً من", "es": "Desde"},
    "Contact for quote": {"fr": "Nous contacter", "it": "Contatta per preventivo", "ar": "اتصل للحصول على عرض", "es": "Contactar para presupuesto"},
    "Or just send a quick question": {"fr": "Ou envoyez simplement une question", "it": "Oppure invia una domanda rapida", "ar": "أو أرسل سؤالاً سريعًا", "es": "O envía una pregunta rápida"},
    "Pricing": {"fr": "Tarif", "it": "Prezzo", "ar": "السعر", "es": "Precio"},
    "Budget": {"fr": "Budget", "it": "Budget", "ar": "الميزانية", "es": "Presupuesto"},

    # ---------- Auth pages ----------
    "Sign in": {"fr": "Se connecter", "it": "Accedi", "ar": "تسجيل الدخول", "es": "Iniciar sesión"},
    "Password": {"fr": "Mot de passe", "it": "Password", "ar": "كلمة المرور", "es": "Contraseña"},
    "Back to home": {"fr": "Retour à l'accueil", "it": "Torna alla home", "ar": "العودة للرئيسية", "es": "Volver al inicio"},
    "Back to sign in": {"fr": "Retour à la connexion", "it": "Torna all'accesso", "ar": "العودة لتسجيل الدخول", "es": "Volver a iniciar sesión"},
    "Check your email": {"fr": "Consultez vos courriels", "it": "Controlla la tua email", "ar": "تحقق من بريدك", "es": "Revisa tu correo"},
    "Are you sure you want to sign out?": {"fr": "Voulez-vous vraiment vous déconnecter ?", "it": "Vuoi davvero disconnetterti?", "ar": "هل تريد تسجيل الخروج؟", "es": "¿Seguro que quieres cerrar sesión?"},

    # ---------- Home page ----------
    "Every celebration deserves the right people.": {
        "fr": "Chaque célébration mérite les bonnes personnes.",
        "it": "Ogni celebrazione merita le persone giuste.",
        "ar": "كل احتفال يستحق الأشخاص المناسبين.",
        "es": "Cada celebración merece a las personas adecuadas.",
    },
    "Start from the moment": {"fr": "Partez du moment", "it": "Inizia dal momento", "ar": "ابدأ من اللحظة", "es": "Empieza por el momento"},
    "Event-first discovery": {"fr": "Découverte par événement", "it": "Scoperta per eventi", "ar": "الاكتشاف حسب الحدث", "es": "Descubrir por evento"},
    "Browse events": {"fr": "Parcourir les événements", "it": "Sfoglia eventi", "ar": "تصفح الأحداث", "es": "Ver eventos"},
    "Browse categories": {"fr": "Parcourir les catégories", "it": "Sfoglia categorie", "ar": "تصفح الفئات", "es": "Ver categorías"},
    "Browse popular events": {"fr": "Événements populaires", "it": "Eventi popolari", "ar": "الأحداث الشائعة", "es": "Eventos populares"},
    "Browse all listings": {"fr": "Toutes les annonces", "it": "Tutti gli annunci", "ar": "كل القوائم", "es": "Todos los anuncios"},
    "Browse by need": {"fr": "Parcourir par besoin", "it": "Sfoglia per esigenza", "ar": "تصفح حسب الحاجة", "es": "Buscar por necesidad"},
    "Explore by need": {"fr": "Explorer par besoin", "it": "Esplora per esigenza", "ar": "استكشف حسب الحاجة", "es": "Explora por necesidad"},

    # ---------- Empty states ----------
    "No listings yet": {"fr": "Aucune annonce pour l'instant", "it": "Ancora nessun annuncio", "ar": "لا توجد قوائم بعد", "es": "Aún no hay anuncios"},
    "No inquiries yet.": {"fr": "Aucune demande pour l'instant.", "it": "Ancora nessuna richiesta.", "ar": "لا توجد استفسارات بعد.", "es": "Aún no hay consultas."},
    "No events yet.": {"fr": "Aucun événement pour l'instant.", "it": "Ancora nessun evento.", "ar": "لا توجد أحداث بعد.", "es": "Aún no hay eventos."},
    "Coming soon": {"fr": "Bientôt disponible", "it": "Prossimamente", "ar": "قريبًا", "es": "Próximamente"},
    "Listings are on the way.": {"fr": "Des annonces arrivent.", "it": "Gli annunci stanno arrivando.", "ar": "القوائم في الطريق.", "es": "Los anuncios están en camino."},

    # ---------- Footer / site meta ----------
    "All rights reserved.": {"fr": "Tous droits réservés.", "it": "Tutti i diritti riservati.", "ar": "جميع الحقوق محفوظة.", "es": "Todos los derechos reservados."},
    "Built with care for family, faith, and community.": {
        "fr": "Construit avec soin pour la famille, la foi et la communauté.",
        "it": "Costruito con cura per la famiglia, la fede e la comunità.",
        "ar": "مصنوع بعناية للعائلة والإيمان والمجتمع.",
        "es": "Hecho con cuidado para la familia, la fe y la comunidad.",
    },

    # ---------- Misc labels ----------
    "Type": {"fr": "Type", "it": "Tipo", "ar": "النوع", "es": "Tipo"},
    "Title": {"fr": "Titre", "it": "Titolo", "ar": "العنوان", "es": "Título"},
    "State": {"fr": "État", "it": "Stato", "ar": "الحالة", "es": "Estado"},
    "Updated": {"fr": "Mis à jour", "it": "Aggiornato", "ar": "تم التحديث", "es": "Actualizado"},
    "Manage": {"fr": "Gérer", "it": "Gestisci", "ar": "إدارة", "es": "Gestionar"},
    "Images": {"fr": "Images", "it": "Immagini", "ar": "الصور", "es": "Imágenes"},
    "Before publish": {"fr": "Avant publication", "it": "Prima di pubblicare", "ar": "قبل النشر", "es": "Antes de publicar"},
    "Ready to publish": {"fr": "Prêt à publier", "it": "Pronto alla pubblicazione", "ar": "جاهز للنشر", "es": "Listo para publicar"},
    "Required": {"fr": "Obligatoire", "it": "Obbligatorio", "ar": "مطلوب", "es": "Obligatorio"},
    "Optional": {"fr": "Facultatif", "it": "Facoltativo", "ar": "اختياري", "es": "Opcional"},
    "Already added": {"fr": "Déjà ajouté", "it": "Già aggiunto", "ar": "مضاف بالفعل", "es": "Ya añadido"},
    "Adornment": {"fr": "Parure", "it": "Ornamento", "ar": "الزينة", "es": "Adorno"},
    "Family": {"fr": "Famille", "it": "Famiglia", "ar": "العائلة", "es": "Familia"},
    "Food": {"fr": "Cuisine", "it": "Cibo", "ar": "الطعام", "es": "Comida"},
    "Eid": {"fr": "Eid", "it": "Eid", "ar": "العيد", "es": "Eid"},
    "Ramadan": {"fr": "Ramadan", "it": "Ramadan", "ar": "رمضان", "es": "Ramadán"},
    "Wedding": {"fr": "Mariage", "it": "Matrimonio", "ar": "الزفاف", "es": "Boda"},

    # ---------- From & To (labels in inboxes) ----------
    "From": {"fr": "De", "it": "Da", "ar": "من", "es": "De"},
    "To": {"fr": "À", "it": "A", "ar": "إلى", "es": "A"},

    # ---------- Search / facets ----------
    "Filter by event": {"fr": "Filtrer par événement", "it": "Filtra per evento", "ar": "التصفية حسب الحدث", "es": "Filtrar por evento"},
    "Filter by category": {"fr": "Filtrer par catégorie", "it": "Filtra per categoria", "ar": "التصفية حسب الفئة", "es": "Filtrar por categoría"},
    "Filter by city": {"fr": "Filtrer par ville", "it": "Filtra per città", "ar": "التصفية حسب المدينة", "es": "Filtrar por ciudad"},
    "Sub-categories": {"fr": "Sous-catégories", "it": "Sottocategorie", "ar": "الفئات الفرعية", "es": "Subcategorías"},
    "Specific events in this hub": {"fr": "Événements spécifiques de cette famille", "it": "Eventi specifici di questo gruppo", "ar": "أحداث محددة في هذه المجموعة", "es": "Eventos específicos de este grupo"},
    "Providers and listings": {"fr": "Prestataires et annonces", "it": "Fornitori e annunci", "ar": "المزودون والقوائم", "es": "Proveedores y anuncios"},

    # ---------- Next action / banners ----------
    "Finish setting up your provider profile": {
        "fr": "Terminez la configuration de votre profil prestataire",
        "it": "Completa la configurazione del tuo profilo",
        "ar": "أكمل إعداد ملفك الشخصي",
        "es": "Termina de configurar tu perfil",
    },
    "Your profile is under review — we'll email you once it's approved.": {
        "fr": "Votre profil est en cours de vérification — nous vous écrirons dès son approbation.",
        "it": "Il tuo profilo è in revisione — ti scriveremo una volta approvato.",
        "ar": "جاري مراجعة ملفك — سنرسل لك رسالة بعد الاعتماد.",
        "es": "Tu perfil está en revisión — te escribiremos cuando sea aprobado.",
    },
    "You're approved — add your first listing to go live.": {
        "fr": "Vous êtes approuvé — ajoutez votre première annonce pour passer en ligne.",
        "it": "Sei approvato — aggiungi il tuo primo annuncio.",
        "ar": "تم اعتمادك — أضف قائمتك الأولى للظهور.",
        "es": "Estás aprobado — añade tu primer anuncio.",
    },
    "You have listings waiting in draft — publish when ready.": {
        "fr": "Des annonces attendent en brouillon — publiez quand vous serez prêt.",
        "it": "Hai annunci in bozza — pubblica quando sei pronto.",
        "ar": "لديك قوائم في المسودة — انشرها عندما تصبح جاهزًا.",
        "es": "Tienes anuncios en borrador — publícalos cuando estés listo.",
    },
    "Everything on this dashboard is visible to you only until then.": {
        "fr": "Tout ce que vous voyez ici n'est visible que par vous jusque-là.",
        "it": "Tutto ciò che vedi qui è visibile solo a te fino ad allora.",
        "ar": "كل ما هنا مرئي لك فقط حتى ذلك الحين.",
        "es": "Todo lo que ves aquí solo lo verás tú hasta entonces.",
    },

    # ---------- Numerical pluralised shorthand (handled via Django blocktrans) ----------
    # These we leave alone — blocktrans plural forms are in the .po file with [0]/[1] variants.

    # ---------- Misc polish ----------
    "Send": {"fr": "Envoyer", "it": "Invia", "ar": "إرسال", "es": "Enviar"},
    "by": {"fr": "par", "it": "di", "ar": "بواسطة", "es": "por"},
    "Where do you need a provider?": {
        "fr": "Où avez-vous besoin d'un prestataire ?",
        "it": "Dove hai bisogno di un fornitore?",
        "ar": "أين تحتاج إلى مزود؟",
        "es": "¿Dónde necesitas un proveedor?",
    },
    "What you're looking for": {"fr": "Ce que vous cherchez", "it": "Cosa cerchi", "ar": "ما تبحث عنه", "es": "Lo que buscas"},
    "Fresh from the community": {"fr": "Fraîchement sorti de la communauté", "it": "Fresco dalla comunità", "ar": "حديث من المجتمع", "es": "Recién llegado de la comunidad"},
    "Other cities": {"fr": "Autres villes", "it": "Altre città", "ar": "مدن أخرى", "es": "Otras ciudades"},
    "Welcome, %(name)s.": {
        "fr": "Bienvenue, %(name)s.",
        "it": "Benvenuto/a, %(name)s.",
        "ar": "مرحبًا، %(name)s.",
        "es": "Bienvenido/a, %(name)s.",
    },
    "Continue as %(email)s": {
        "fr": "Continuer en tant que %(email)s",
        "it": "Continua come %(email)s",
        "ar": "المتابعة بحساب %(email)s",
        "es": "Continuar como %(email)s",
    },

    # =======================================================================
    # M8.65 — Long-form copy + flash messages + market polish.
    # =======================================================================

    # ---------- Home hero + long marketing copy ----------
    "From Aqiqah to Nikah, Ramadan tables to Eid mornings — discover thoughtfully curated providers for the moments that matter most.": {
        "fr": "De l'Aqiqah au Nikah, des tables de Ramadan aux matins d'Eid — découvrez des prestataires triés sur le volet pour les moments qui comptent le plus.",
        "it": "Dall'Aqiqah al Nikah, dalle tavole del Ramadan alle mattine di Eid — scopri fornitori selezionati con cura per i momenti che contano davvero.",
        "ar": "من العقيقة إلى النكاح، ومن موائد رمضان إلى صباح العيد — اكتشفوا مزودين منتقين بعناية لأهم اللحظات.",
        "es": "Desde la Aqiqah hasta el Nikah, de las mesas de Ramadán a las mañanas de Eid — descubre proveedores cuidadosamente seleccionados para los momentos más importantes.",
    },
    "An event-driven marketplace for the Muslim and Arab community. Start from the moment — Aqiqah, Nikah, Ramadan, Eid — and find the right people for it, nearby.": {
        "fr": "Une place de marché pensée autour des événements, pour la communauté musulmane et arabe. Partez du moment — Aqiqah, Nikah, Ramadan, Eid — et trouvez les bonnes personnes à proximité.",
        "it": "Un marketplace costruito intorno agli eventi, per la comunità musulmana e araba. Parti dal momento — Aqiqah, Nikah, Ramadan, Eid — e trova le persone giuste vicino a te.",
        "ar": "سوق مبني حول المناسبات، لخدمة المجتمع المسلم والعربي. ابدأ من اللحظة — عقيقة، نكاح، رمضان، عيد — واعثر على الأشخاص المناسبين قريبًا منك.",
        "es": "Un mercado diseñado alrededor de los eventos para la comunidad musulmana y árabe. Empieza por el momento — Aqiqah, Nikah, Ramadán, Eid — y encuentra a las personas adecuadas cerca de ti.",
    },
    "The Muslim and Arab calendar is full of defining events. Start with the moment, and let the right providers come to you.": {
        "fr": "Le calendrier musulman et arabe est riche en moments forts. Commencez par l'événement, et laissez les bons prestataires venir à vous.",
        "it": "Il calendario musulmano e arabo è ricco di momenti forti. Parti dall'evento e lascia che i fornitori giusti arrivino a te.",
        "ar": "التقويم الإسلامي والعربي مليء باللحظات المميزة. ابدأ من الحدث، ودع المزودين المناسبين يأتون إليك.",
        "es": "El calendario musulmán y árabe está lleno de momentos clave. Empieza por el evento y deja que los proveedores adecuados lleguen a ti.",
    },
    "From a single dish to a full celebration.": {
        "fr": "D'un plat unique à une célébration complète.",
        "it": "Da un singolo piatto a una festa completa.",
        "ar": "من طبق واحد إلى احتفال كامل.",
        "es": "Desde un solo plato hasta una celebración completa.",
    },
    "Browse by category when you already know what you're after — food, beauty, attire, decor, gifts, or the people who make events happen.": {
        "fr": "Parcourez par catégorie quand vous savez déjà ce que vous cherchez — cuisine, beauté, tenues, décor, cadeaux ou les professionnels qui font vivre l'événement.",
        "it": "Sfoglia per categoria quando sai già cosa cerchi — cibo, bellezza, abbigliamento, decor, regali o i professionisti che animano l'evento.",
        "ar": "تصفح حسب الفئة عندما تعرف ما تبحث عنه — طعام، تجميل، ملابس، ديكور، هدايا، أو الأشخاص الذين ينظمون المناسبات.",
        "es": "Navega por categoría cuando ya sabes lo que buscas — comida, belleza, ropa, decoración, regalos o las personas que hacen realidad los eventos.",
    },
    "Curated for the celebrations you know by heart.": {
        "fr": "Pensé pour les célébrations que vous connaissez par cœur.",
        "it": "Pensato per le celebrazioni che conosci a memoria.",
        "ar": "مُعد خصيصًا للاحتفالات التي تعرفها عن ظهر قلب.",
        "es": "Hecho para las celebraciones que conoces de memoria.",
    },
    "A growing library of trusted providers across every defining moment in the Muslim and Arab calendar.": {
        "fr": "Une bibliothèque grandissante de prestataires de confiance pour chaque moment fort du calendrier musulman et arabe.",
        "it": "Una libreria in crescita di fornitori affidabili per ogni momento importante del calendario musulmano e arabo.",
        "ar": "مكتبة متنامية من المزودين الموثوقين لكل لحظة مهمة في التقويم الإسلامي والعربي.",
        "es": "Una biblioteca creciente de proveedores de confianza para cada momento importante del calendario musulmán y árabe.",
    },
    "Quality, community, and cultural fluency.": {
        "fr": "Qualité, communauté et fluidité culturelle.",
        "it": "Qualità, comunità e fluidità culturale.",
        "ar": "جودة ومجتمع وفهم ثقافي.",
        "es": "Calidad, comunidad y sensibilidad cultural.",
    },
    "We manually review every provider. No generic marketplace noise — just people who understand the moments we're all building toward.": {
        "fr": "Nous validons chaque prestataire manuellement. Pas de bruit de marketplace générique — seulement des personnes qui comprennent les moments vers lesquels nous construisons tous.",
        "it": "Rivediamo manualmente ogni fornitore. Niente rumore da marketplace generico — solo persone che capiscono i momenti che stiamo tutti costruendo.",
        "ar": "نراجع كل مزود يدويًا. لا ضوضاء عامة من الأسواق — فقط أشخاص يفهمون اللحظات التي نبنيها معًا.",
        "es": "Revisamos cada proveedor manualmente. Sin ruido genérico de marketplace — solo personas que entienden los momentos que todos estamos construyendo.",
    },
    "Vetted providers": {"fr": "Prestataires vérifiés", "it": "Fornitori selezionati", "ar": "مزودون معتمدون", "es": "Proveedores verificados"},
    "Built around your moments": {"fr": "Conçu autour de vos moments", "it": "Pensato per i tuoi momenti", "ar": "مصمم حول لحظاتك", "es": "Diseñado para tus momentos"},
    "Local and trusted": {"fr": "Local et de confiance", "it": "Locale e affidabile", "ar": "محلي وموثوق", "es": "Local y de confianza"},
    "Arabic, English, French": {"fr": "Arabe, anglais, français", "it": "Arabo, inglese, francese", "ar": "العربية والإنجليزية والفرنسية", "es": "Árabe, inglés, francés"},
    "Every provider is manually approved before they appear. We prioritise craft, responsiveness, and community fit.": {
        "fr": "Chaque prestataire est validé manuellement avant d'apparaître. Nous privilégions le métier, la réactivité et l'adéquation communautaire.",
        "it": "Ogni fornitore viene approvato manualmente prima di apparire. Privilegiamo mestiere, reattività e affinità con la comunità.",
        "ar": "يُعتمد كل مزود يدويًا قبل ظهوره. نعطي الأولوية للحرفة وسرعة الاستجابة والانسجام المجتمعي.",
        "es": "Cada proveedor se aprueba manualmente antes de aparecer. Priorizamos el oficio, la capacidad de respuesta y la afinidad con la comunidad.",
    },
    "Discovery starts with the event — Nikah, Eid, Ramadan — so you see providers ready for what you actually need.": {
        "fr": "La découverte commence par l'événement — Nikah, Eid, Ramadan — pour que vous voyiez les prestataires prêts pour ce dont vous avez vraiment besoin.",
        "it": "La scoperta parte dall'evento — Nikah, Eid, Ramadan — così vedi fornitori pronti per ciò che ti serve davvero.",
        "ar": "يبدأ الاكتشاف من الحدث — نكاح، عيد، رمضان — لترى المزودين الجاهزين فعلاً لما تحتاجه.",
        "es": "El descubrimiento empieza por el evento — Nikah, Eid, Ramadán — para que veas proveedores listos para lo que realmente necesitas.",
    },
    "Providers and browsers meet in their own language. The site is right-to-left ready from day one.": {
        "fr": "Prestataires et visiteurs se rencontrent dans leur propre langue. Le site est prêt pour le sens droite-gauche dès le premier jour.",
        "it": "Fornitori e visitatori si incontrano nella loro lingua. Il sito è pronto per il senso destra-sinistra fin dal primo giorno.",
        "ar": "يلتقي المزودون والزوار بلغتهم الخاصة. الموقع جاهز للكتابة من اليمين إلى اليسار منذ اليوم الأول.",
        "es": "Proveedores y visitantes se encuentran en su propio idioma. El sitio está listo para derecha-a-izquierda desde el primer día.",
    },
    "Proximity matters. Providers who serve your area surface first, with clear contact and a reputation that travels.": {
        "fr": "La proximité compte. Les prestataires qui couvrent votre zone apparaissent en premier, avec un contact clair et une réputation qui les précède.",
        "it": "La vicinanza conta. I fornitori che servono la tua zona appaiono per primi, con contatti chiari e una reputazione che li precede.",
        "ar": "القُرب مهم. يظهر المزودون الذين يخدمون منطقتك أولًا، بتفاصيل تواصل واضحة وسمعة تسبقهم.",
        "es": "La proximidad importa. Los proveedores que cubren tu zona aparecen primero, con contacto claro y una reputación que les precede.",
    },
    "Every moment, handled with care.": {
        "fr": "Chaque moment, géré avec soin.",
        "it": "Ogni momento, curato nei dettagli.",
        "ar": "كل لحظة، تُعتنى بها بكل دقة.",
        "es": "Cada momento, tratado con cuidado.",
    },
    "Moments that matter": {"fr": "Des moments qui comptent", "it": "Momenti che contano", "ar": "لحظات مهمة", "es": "Momentos importantes"},
    "Why Souk": {"fr": "Pourquoi Souk", "it": "Perché Souk", "ar": "لماذا Souk", "es": "Por qué Souk"},
    "Reach families who are ready to book — at the right moment.": {
        "fr": "Atteignez des familles prêtes à réserver — au bon moment.",
        "it": "Raggiungi famiglie pronte a prenotare — al momento giusto.",
        "ar": "تواصلوا مع عائلات مستعدة للحجز — في الوقت المناسب.",
        "es": "Llega a familias listas para reservar — en el momento adecuado.",
    },
    "Souk is built for providers who serve the community: caterers, henna artists, photographers, tailors, calligraphers, and more. List once, get found for every event that fits.": {
        "fr": "Souk est pensé pour les prestataires au service de la communauté : traiteurs, artistes du henné, photographes, couturiers, calligraphes et plus encore. Publiez une fois, soyez trouvé pour chaque événement pertinent.",
        "it": "Souk è pensato per i fornitori al servizio della comunità: catering, artisti dell'henné, fotografi, sarti, calligrafi e altro. Pubblica una volta, vieni trovato per ogni evento adatto.",
        "ar": "Souk مبني للمزودين في خدمة المجتمع: متعهدو طعام، فنانو حناء، مصورون، خياطون، خطّاطون والمزيد. انشر مرة، وتظهر لكل مناسبة تناسبك.",
        "es": "Souk está hecho para los proveedores que sirven a la comunidad: catering, artistas de henna, fotógrafos, sastres, calígrafos y más. Publica una vez, aparece en cada evento relevante.",
    },
    "Become a provider": {"fr": "Devenir prestataire", "it": "Diventa fornitore", "ar": "كن مزودًا", "es": "Hazte proveedor"},

    # ---------- Moments mosaic ----------
    "Nikah & Walima": {"fr": "Nikah et Walima", "it": "Nikah e Walima", "ar": "النكاح والوليمة", "es": "Nikah y Walima"},
    "Iftar tables & gifting": {"fr": "Tables d'iftar et cadeaux", "it": "Tavole di iftar e regali", "ar": "موائد الإفطار والهدايا", "es": "Mesas de iftar y regalos"},
    "Sweets & full catering": {"fr": "Desserts et traiteur complet", "it": "Dolci e catering completo", "ar": "حلويات وضيافة كاملة", "es": "Dulces y catering completo"},
    "Henna artists & modest fashion": {"fr": "Henné et mode pudique", "it": "Henné e moda modesta", "ar": "فنانات الحناء والأزياء المحتشمة", "es": "Henna y moda modesta"},
    "Gatherings & hosting": {"fr": "Rassemblements et accueil", "it": "Incontri e ospitalità", "ar": "اللقاءات والاستضافة", "es": "Reuniones y anfitrionaje"},
    "Eid outfits & gifts": {"fr": "Tenues et cadeaux d'Eid", "it": "Outfit e regali per Eid", "ar": "ملابس وهدايا العيد", "es": "Conjuntos y regalos de Eid"},
    "Officiants, catering, photography, and decor.": {"fr": "Officiants, traiteurs, photographes et décorateurs.", "it": "Officianti, catering, fotografi e decorazioni.", "ar": "عقد القِران، ضيافة، تصوير، وديكور.", "es": "Oficiantes, catering, fotografía y decoración."},
    "Dates, catering boxes, lanterns, and gifts.": {"fr": "Dattes, coffrets traiteur, lanternes et cadeaux.", "it": "Datteri, cofanetti gastronomici, lanterne e regali.", "ar": "تمور، علب ضيافة، فوانيس وهدايا.", "es": "Dátiles, cajas gastronómicas, linternas y regalos."},
    "From single-dish desserts to end-to-end catering.": {"fr": "Du simple dessert au service traiteur complet.", "it": "Dal singolo dolce al servizio completo.", "ar": "من حلوى واحدة إلى ضيافة متكاملة.", "es": "Desde un postre hasta servicio de catering completo."},
    "Bridal henna, makeup, abayas, and attire.": {"fr": "Henné de mariée, maquillage, abayas et tenues.", "it": "Henné da sposa, trucco, abaya e abiti.", "ar": "حناء العروس، مكياج، عبايات وأزياء.", "es": "Henna nupcial, maquillaje, abayas y vestimenta."},
    "Majlis setup, hosting, and welcoming guests.": {"fr": "Installation de majlis, accueil et réception des invités.", "it": "Allestimento majlis, ospitalità e accoglienza.", "ar": "تجهيز المجلس واستقبال الضيوف.", "es": "Preparación de majlis, anfitrionaje y recepción."},
    "Outfits, sweets, decor, and thoughtful gifts.": {"fr": "Tenues, douceurs, décor et cadeaux attentionnés.", "it": "Abiti, dolci, decor e regali curati.", "ar": "ملابس وحلويات وديكور وهدايا مختارة.", "es": "Vestimenta, dulces, decoración y regalos cuidados."},

    # ---------- Trust strip (home) ----------
    "curated event hubs": {"fr": "familles d'événements", "it": "gruppi di eventi curati", "ar": "مجموعات أحداث منتقاة", "es": "grupos de eventos seleccionados"},
    "specific moments": {"fr": "moments spécifiques", "it": "momenti specifici", "ar": "لحظات محددة", "es": "momentos específicos"},
    "category families": {"fr": "familles de catégories", "it": "famiglie di categorie", "ar": "عائلات الفئات", "es": "familias de categorías"},
    "manually vetted": {"fr": "validé manuellement", "it": "verificato manualmente", "ar": "معتمد يدويًا", "es": "verificado manualmente"},

    # ---------- Onboarding wizard long-form descriptions ----------
    "Tell us the name customers will see and a short story about your craft.": {
        "fr": "Indiquez le nom que verront les clients et racontez brièvement votre savoir-faire.",
        "it": "Dicci il nome che vedranno i clienti e una breve storia sul tuo mestiere.",
        "ar": "أخبرنا بالاسم الذي سيراه العملاء واروِ قصة قصيرة عن مهنتك.",
        "es": "Dinos el nombre que verán los clientes y una breve historia sobre tu oficio.",
    },
    "Pick the events and categories where you shine — we'll surface you there.": {
        "fr": "Choisissez les événements et catégories où vous excellez — nous vous y mettrons en avant.",
        "it": "Scegli gli eventi e le categorie in cui eccelli — ti metteremo in evidenza lì.",
        "ar": "اختر الأحداث والفئات التي تبرع فيها — وسنُظهرك فيها.",
        "es": "Elige los eventos y categorías donde destacas — te pondremos ahí.",
    },
    "How customers reach you. Email and phone are required; WhatsApp and Instagram are a nice touch.": {
        "fr": "Comment les clients vous contactent. Courriel et téléphone requis ; WhatsApp et Instagram sont un plus.",
        "it": "Come i clienti ti contattano. Email e telefono richiesti; WhatsApp e Instagram sono un plus.",
        "ar": "كيف يتواصل معك العملاء. البريد والهاتف إلزاميان؛ واتساب وإنستغرام إضافة جيدة.",
        "es": "Cómo te contactan los clientes. Correo y teléfono obligatorios; WhatsApp e Instagram son un plus.",
    },
    "A strong first listing makes approval easier. One photo and a few lines is enough to start — you can polish it later.": {
        "fr": "Une première annonce soignée facilite la validation. Une photo et quelques lignes suffisent pour démarrer — vous pourrez la peaufiner plus tard.",
        "it": "Un primo annuncio curato facilita l'approvazione. Una foto e poche righe bastano per iniziare — potrai rifinirlo dopo.",
        "ar": "قائمة أولى قوية تُسهِّل الاعتماد. صورة وبضعة أسطر تكفي للبدء — يمكنك تحسينها لاحقًا.",
        "es": "Un primer anuncio cuidado facilita la aprobación. Una foto y unas líneas bastan para empezar — podrás pulirlo después.",
    },
    "A quick scan of everything you've entered. Submit when you're ready.": {
        "fr": "Un rapide coup d'œil sur tout ce que vous avez saisi. Envoyez quand vous êtes prêt.",
        "it": "Una rapida occhiata a tutto ciò che hai inserito. Invia quando sei pronto.",
        "ar": "نظرة سريعة على كل ما أدخلته. أرسل عندما تكون جاهزًا.",
        "es": "Un vistazo rápido a todo lo que has introducido. Envía cuando estés listo.",
    },
    "We'll review your profile and notify you once approved — usually within a business day. You'll land on the provider dashboard where you can keep polishing your listing.": {
        "fr": "Nous vérifierons votre profil et vous notifierons dès qu'il sera approuvé — habituellement dans la journée ouvrable. Vous atterrirez sur le tableau de bord pour continuer à peaufiner votre annonce.",
        "it": "Verificheremo il tuo profilo e ti avviseremo una volta approvato — di solito entro una giornata lavorativa. Atterrerai sul pannello per continuare a rifinire l'annuncio.",
        "ar": "سنراجع ملفك ونُعلمك حال اعتماده — عادةً خلال يوم عمل. ستصل إلى لوحة التحكم لمتابعة تحسين قائمتك.",
        "es": "Revisaremos tu perfil y te avisaremos cuando sea aprobado — habitualmente en un día laborable. Aterrizarás en el panel para seguir puliendo tu anuncio.",
    },
    "One short paragraph. Who are you, what do you do, and what makes your craft yours?": {
        "fr": "Un court paragraphe. Qui êtes-vous, que faites-vous, et qu'est-ce qui rend votre savoir-faire unique ?",
        "it": "Un breve paragrafo. Chi sei, cosa fai e cosa rende unico il tuo mestiere?",
        "ar": "فقرة قصيرة. من أنت، ماذا تفعل، وما الذي يميز حرفتك؟",
        "es": "Un breve párrafo. ¿Quién eres, qué haces y qué hace único tu oficio?",
    },
    "1-2 short paragraphs. Who you are, what you make, and what makes it yours.": {
        "fr": "1 à 2 courts paragraphes. Qui vous êtes, ce que vous faites, et ce qui vous distingue.",
        "it": "1-2 brevi paragrafi. Chi sei, cosa fai e cosa ti distingue.",
        "ar": "فقرة أو فقرتان قصيرتان. من أنت، ماذا تصنع، وما الذي يميزك.",
        "es": "1-2 párrafos breves. Quién eres, qué haces y qué te distingue.",
    },
    "This shows on every listing, inquiry, and review. Choose carefully — it's editable later but not instantly.": {
        "fr": "Il apparaît sur chaque annonce, demande et avis. Choisissez avec soin — modifiable plus tard mais pas instantanément.",
        "it": "Compare su ogni annuncio, richiesta e recensione. Scegli con cura — modificabile dopo, ma non istantaneamente.",
        "ar": "يظهر في كل قائمة واستفسار ومراجعة. اختر بعناية — قابل للتعديل لاحقًا لكن ليس فوريًا.",
        "es": "Aparece en cada anuncio, consulta y reseña. Elige con cuidado — editable después, pero no al instante.",
    },
    "Belgium-first during launch. France and Italy open up later.": {
        "fr": "Belgique d'abord au lancement. La France et l'Italie ouvriront ensuite.",
        "it": "Prima il Belgio al lancio. Francia e Italia apriranno in seguito.",
        "ar": "بلجيكا أولًا عند الإطلاق. فرنسا وإيطاليا لاحقًا.",
        "es": "Bélgica primero en el lanzamiento. Francia e Italia más adelante.",
    },
    "Optional at this step — add it now if you have it handy.": {
        "fr": "Facultatif à cette étape — ajoutez-le maintenant si vous l'avez sous la main.",
        "it": "Facoltativo a questo passo — aggiungilo ora se lo hai a portata di mano.",
        "ar": "اختياري في هذه الخطوة — أضفه الآن إن كان متوفرًا.",
        "es": "Opcional en este paso — añádelo ahora si lo tienes a mano.",
    },
    "Select every event you'd be happy to quote for. You can change this later.": {
        "fr": "Sélectionnez tous les événements pour lesquels vous seriez prêt à chiffrer. Modifiable plus tard.",
        "it": "Seleziona tutti gli eventi per cui saresti disposto a preventivare. Modificabile dopo.",
        "ar": "اختر كل الأحداث التي يسعدك تقديم عرض سعر لها. يمكن التعديل لاحقًا.",
        "es": "Selecciona todos los eventos para los que estarías dispuesto a presupuestar. Editable después.",
    },
    "The broader service areas your business operates in.": {
        "fr": "Les grands domaines de service dans lesquels vous opérez.",
        "it": "Le aree di servizio più ampie in cui operi.",
        "ar": "مجالات الخدمة الأوسع التي تعمل فيها.",
        "es": "Las áreas de servicio más amplias donde operas.",
    },
    "Pick every city or Brussels commune you can travel to. Customers filter by this.": {
        "fr": "Choisissez chaque ville ou commune bruxelloise où vous pouvez vous déplacer. Les clients filtrent là-dessus.",
        "it": "Scegli ogni città o comune di Bruxelles dove puoi spostarti. I clienti filtrano su questo.",
        "ar": "اختر كل مدينة أو بلدية في بروكسل يمكنك السفر إليها. يصفي العملاء النتائج بناءً على ذلك.",
        "es": "Elige cada ciudad o comuna de Bruselas a la que puedes desplazarte. Los clientes filtran por esto.",
    },
    "At least one. French and Dutch are common in Belgium.": {
        "fr": "Au moins une. Le français et le néerlandais sont courants en Belgique.",
        "it": "Almeno una. Francese e olandese sono comuni in Belgio.",
        "ar": "لغة واحدة على الأقل. الفرنسية والهولندية شائعتان في بلجيكا.",
        "es": "Al menos uno. Francés y neerlandés son comunes en Bélgica.",
    },
    "Pick at least one event or category so we know how to showcase you.": {
        "fr": "Choisissez au moins un événement ou une catégorie pour que nous sachions comment vous présenter.",
        "it": "Scegli almeno un evento o una categoria così sappiamo come presentarti.",
        "ar": "اختر حدثًا أو فئة واحدة على الأقل حتى نعرف كيف نُبرزك.",
        "es": "Elige al menos un evento o categoría para saber cómo presentarte.",
    },
    "Providers with a verifiable KBO/BCE and VAT number get a visible trust badge. Optional, but strongly recommended for Belgian businesses.": {
        "fr": "Les prestataires avec un numéro BCE/KBO et de TVA vérifiable obtiennent un badge de confiance visible. Facultatif, mais fortement recommandé pour les entreprises belges.",
        "it": "I fornitori con un numero BCE/KBO e partita IVA verificabile ottengono un badge di fiducia visibile. Facoltativo, ma fortemente consigliato per le aziende belghe.",
        "ar": "يحصل المزودون الذين لديهم رقم BCE/KBO ورقم ضريبي قابل للتحقق على شارة ثقة ظاهرة. اختياري، لكنه موصى به بشدة للأعمال البلجيكية.",
        "es": "Los proveedores con un número BCE/KBO y NIF verificables obtienen un distintivo de confianza visible. Opcional, pero muy recomendado para empresas belgas.",
    },
    "Belgian BCE/KBO number — 10 digits. Verifiable businesses get a visible trust badge.": {
        "fr": "Numéro BCE/KBO belge — 10 chiffres. Les entreprises vérifiables obtiennent un badge de confiance visible.",
        "it": "Numero BCE/KBO belga — 10 cifre. Le aziende verificabili ottengono un badge di fiducia visibile.",
        "ar": "رقم BCE/KBO البلجيكي — 10 أرقام. تحصل الأعمال القابلة للتحقق على شارة ثقة ظاهرة.",
        "es": "Número BCE/KBO belga — 10 dígitos. Los negocios verificables reciben un distintivo de confianza.",
    },
    "Optional. Required if you plan to issue invoices.": {
        "fr": "Facultatif. Requis si vous comptez émettre des factures.",
        "it": "Facoltativo. Obbligatorio se intendi emettere fatture.",
        "ar": "اختياري. مطلوب إن كنت تنوي إصدار فواتير.",
        "es": "Opcional. Obligatorio si vas a emitir facturas.",
    },
    "Customers often filter on this. Switch on if you can invoice.": {
        "fr": "Les clients filtrent souvent sur ce critère. Activez-le si vous pouvez facturer.",
        "it": "I clienti filtrano spesso su questo. Attivalo se puoi fatturare.",
        "ar": "يصفي العملاء النتائج غالبًا حسب هذا. فعّله إن كنت تستطيع إصدار فواتير.",
        "es": "Los clientes filtran a menudo por esto. Actívalo si puedes facturar.",
    },
    "A single good photo goes a long way. You can add more later.": {
        "fr": "Une bonne photo suffit pour commencer. Vous pourrez en ajouter d'autres plus tard.",
        "it": "Una sola buona foto fa molto. Ne potrai aggiungere altre dopo.",
        "ar": "صورة واحدة جيدة تكفي. يمكنك إضافة المزيد لاحقًا.",
        "es": "Una buena foto hace mucho. Podrás añadir más después.",
    },
    "What do you offer, who is it for, and what makes it stand out?": {
        "fr": "Que proposez-vous, à qui s'adresse cette offre, et qu'est-ce qui la distingue ?",
        "it": "Cosa offri, a chi è rivolto e cosa lo rende unico?",
        "ar": "ماذا تقدم، لمن هو موجه، وما الذي يميزه؟",
        "es": "¿Qué ofreces, para quién es y qué lo hace destacar?",
    },
    "You can translate it into other languages later from the listing editor.": {
        "fr": "Vous pourrez le traduire dans d'autres langues plus tard depuis l'éditeur d'annonce.",
        "it": "Potrai tradurlo in altre lingue dall'editor dell'annuncio.",
        "ar": "يمكنك ترجمته إلى لغات أخرى لاحقًا من محرر القائمة.",
        "es": "Podrás traducirlo a otros idiomas desde el editor del anuncio.",
    },
    "JPG or PNG, at least 1200px wide for the best look. Skip if you prefer to add photos later.": {
        "fr": "JPG ou PNG, au moins 1200 px de large pour un meilleur rendu. Passez si vous préférez ajouter des photos plus tard.",
        "it": "JPG o PNG, almeno 1200 px di larghezza per il miglior risultato. Salta se preferisci aggiungere foto dopo.",
        "ar": "JPG أو PNG، بعرض 1200 بيكسل على الأقل للحصول على أفضل مظهر. تخطَّ إذا كنت تفضل الإضافة لاحقًا.",
        "es": "JPG o PNG, mínimo 1200px de ancho para el mejor resultado. Omite si prefieres añadir fotos después.",
    },
    "Without the @. Strongly recommended — visual proof matters in our categories.": {
        "fr": "Sans le @. Fortement recommandé — la preuve visuelle compte dans nos catégories.",
        "it": "Senza la @. Fortemente consigliato — la prova visiva conta nelle nostre categorie.",
        "ar": "بدون @. يُنصح به بشدة — الدليل البصري مهم في فئاتنا.",
        "es": "Sin la @. Muy recomendado — la prueba visual importa en nuestras categorías.",
    },
    "Optional. Include country code, e.g. +32…": {
        "fr": "Facultatif. Indiquez l'indicatif du pays, par ex. +32…",
        "it": "Facoltativo. Includi il prefisso internazionale, ad es. +32…",
        "ar": "اختياري. أضف رمز البلد، مثلًا +32…",
        "es": "Opcional. Incluye el prefijo de país, ej. +32…",
    },

    # ---------- Onboarding — "How you deliver" help text ----------
    "You travel to the customer's venue.": {"fr": "Vous vous déplacez sur le lieu du client.", "it": "Ti sposti nel luogo del cliente.", "ar": "أنت تسافر إلى مكان العميل.", "es": "Te desplazas al lugar del cliente."},
    "Customers come to your studio/shop.": {"fr": "Les clients viennent à votre atelier ou boutique.", "it": "I clienti vengono nel tuo studio/negozio.", "ar": "يأتي العملاء إلى الاستوديو أو المتجر.", "es": "Los clientes vienen a tu estudio o tienda."},
    "You ship products or deliver orders.": {"fr": "Vous expédiez des produits ou livrez des commandes.", "it": "Spedisci prodotti o consegni ordini.", "ar": "أنت تشحن المنتجات أو توصل الطلبات.", "es": "Envías productos o entregas pedidos."},

    # ---------- Legal form labels (polish) ----------
    "Independent / sole trader": {"fr": "Indépendant / Personne physique", "it": "Ditta individuale", "ar": "عامل مستقل / شركة فردية", "es": "Autónomo / Empresario individual"},
    "SRL / SPRL": {"fr": "SRL / SPRL", "it": "SRL (Belgio)", "ar": "SRL / SPRL", "es": "SRL / SPRL"},
    "SA": {"fr": "SA", "it": "SA (Società per azioni)", "ar": "SA", "es": "SA"},
    "ASBL (non-profit)": {"fr": "ASBL (association sans but lucratif)", "it": "ASBL (associazione senza scopo di lucro)", "ar": "ASBL (منظمة غير ربحية)", "es": "ASBL (asociación sin fines de lucro)"},
    "Other": {"fr": "Autre", "it": "Altro", "ar": "أخرى", "es": "Otro"},

    # ---------- Flash messages — workflow ----------
    "Your provider profile was submitted and is pending review.": {
        "fr": "Votre profil prestataire a été soumis et est en attente de validation.",
        "it": "Il tuo profilo fornitore è stato inviato ed è in attesa di revisione.",
        "ar": "تم إرسال ملفك كمزود وهو بانتظار المراجعة.",
        "es": "Tu perfil de proveedor se ha enviado y está pendiente de revisión.",
    },
    "Thanks — your provider profile is submitted. We'll notify you as soon as it's approved.": {
        "fr": "Merci — votre profil prestataire est envoyé. Nous vous notifierons dès son approbation.",
        "it": "Grazie — il tuo profilo fornitore è stato inviato. Ti avviseremo appena verrà approvato.",
        "ar": "شكرًا — تم إرسال ملفك كمزود. سنُعلمك فور اعتماده.",
        "es": "Gracias — tu perfil de proveedor se ha enviado. Te avisaremos en cuanto sea aprobado.",
    },
    "Your inquiry was sent. The provider will reach out by email.": {
        "fr": "Votre demande a été envoyée. Le prestataire vous contactera par courriel.",
        "it": "La tua richiesta è stata inviata. Il fornitore ti contatterà via email.",
        "ar": "تم إرسال استفسارك. سيتواصل معك المزود بالبريد الإلكتروني.",
        "es": "Tu consulta se ha enviado. El proveedor te contactará por correo.",
    },
    "Your quote request was sent. The provider will reach out with an estimate.": {
        "fr": "Votre demande de devis a été envoyée. Le prestataire vous contactera avec une estimation.",
        "it": "La tua richiesta di preventivo è stata inviata. Il fornitore ti contatterà con una stima.",
        "ar": "تم إرسال طلب عرض الأسعار. سيتواصل معك المزود بتقدير.",
        "es": "Tu solicitud de presupuesto se ha enviado. El proveedor te contactará con una estimación.",
    },
    "Listing is now %(state)s.": {
        "fr": "L'annonce est maintenant %(state)s.",
        "it": "L'annuncio è ora %(state)s.",
        "ar": "القائمة الآن %(state)s.",
        "es": "El anuncio ahora está %(state)s.",
    },
    "Added to your favorites.": {"fr": "Ajouté à vos favoris.", "it": "Aggiunto ai preferiti.", "ar": "تمت الإضافة إلى المفضلة.", "es": "Añadido a tus favoritos."},
    "Removed from your favorites.": {"fr": "Retiré de vos favoris.", "it": "Rimosso dai preferiti.", "ar": "تمت الإزالة من المفضلة.", "es": "Eliminado de tus favoritos."},
    "Your review was submitted and is pending review.": {
        "fr": "Votre avis a été soumis et est en attente de modération.",
        "it": "La tua recensione è stata inviata ed è in attesa di revisione.",
        "ar": "تم إرسال مراجعتك وهي بانتظار المراجعة.",
        "es": "Tu reseña se ha enviado y está pendiente de revisión.",
    },
    "Your provider profile must be approved before you can do that.": {
        "fr": "Votre profil prestataire doit être validé avant de pouvoir faire cela.",
        "it": "Il tuo profilo fornitore deve essere approvato prima di poterlo fare.",
        "ar": "يجب اعتماد ملفك كمزود قبل أن تتمكن من فعل ذلك.",
        "es": "Tu perfil de proveedor debe aprobarse antes de poder hacer eso.",
    },
    "Could not change state: %(detail)s": {
        "fr": "Impossible de changer l'état : %(detail)s",
        "it": "Impossibile cambiare stato: %(detail)s",
        "ar": "تعذّر تغيير الحالة: %(detail)s",
        "es": "No se pudo cambiar el estado: %(detail)s",
    },
    "Could not change status: %(detail)s": {
        "fr": "Impossible de changer le statut : %(detail)s",
        "it": "Impossibile cambiare lo stato: %(detail)s",
        "ar": "تعذّر تغيير الحالة: %(detail)s",
        "es": "No se pudo cambiar el estado: %(detail)s",
    },

    # ---------- Public provider/listing support copy ----------
    "A review of your overall experience with this provider.": {
        "fr": "Un avis sur votre expérience globale avec ce prestataire.",
        "it": "Una recensione della tua esperienza complessiva con questo fornitore.",
        "ar": "مراجعة لتجربتك العامة مع هذا المزود.",
        "es": "Una reseña de tu experiencia global con este proveedor.",
    },
    "A specific review for this listing by %(name)s.": {
        "fr": "Un avis spécifique sur cette annonce de %(name)s.",
        "it": "Una recensione specifica per questo annuncio di %(name)s.",
        "ar": "مراجعة خاصة لهذه القائمة من %(name)s.",
        "es": "Una reseña específica para este anuncio de %(name)s.",
    },
    "Be the first to share your experience after working with this provider.": {
        "fr": "Soyez le premier à partager votre expérience avec ce prestataire.",
        "it": "Sii il primo a condividere la tua esperienza con questo fornitore.",
        "ar": "كن أول من يشارك تجربته مع هذا المزود.",
        "es": "Sé el primero en compartir tu experiencia con este proveedor.",
    },
    "Reviewing unlocks after the provider has replied to or closed an inquiry from you.": {
        "fr": "Laisser un avis est possible après que le prestataire a répondu à ou clôturé une de vos demandes.",
        "it": "Lasciare una recensione si sblocca dopo che il fornitore ha risposto o chiuso una tua richiesta.",
        "ar": "يمكن ترك المراجعة بعد أن يرد المزود على استفسارك أو يغلقه.",
        "es": "Dejar una reseña se desbloquea después de que el proveedor haya respondido o cerrado una consulta tuya.",
    },
    "You have already reviewed this provider.": {"fr": "Vous avez déjà laissé un avis pour ce prestataire.", "it": "Hai già recensito questo fornitore.", "ar": "لقد راجعت هذا المزود من قبل.", "es": "Ya has reseñado a este proveedor."},
    "You have already reviewed this listing.": {"fr": "Vous avez déjà laissé un avis pour cette annonce.", "it": "Hai già recensito questo annuncio.", "ar": "لقد راجعت هذه القائمة من قبل.", "es": "Ya has reseñado este anuncio."},
    "Send a structured request — date, headcount, budget — and get a tailored estimate.": {
        "fr": "Envoyez une demande structurée — date, nombre d'invités, budget — et recevez une estimation sur mesure.",
        "it": "Invia una richiesta strutturata — data, numero di ospiti, budget — e ricevi una stima su misura.",
        "ar": "أرسل طلبًا مُنظمًا — التاريخ، عدد الضيوف، الميزانية — واحصل على تقدير مخصص.",
        "es": "Envía una solicitud estructurada — fecha, número de invitados, presupuesto — y recibe una estimación a medida.",
    },
    "Faster — but the provider may need to ask follow-up details.": {
        "fr": "Plus rapide — mais le prestataire pourra avoir besoin de détails complémentaires.",
        "it": "Più veloce — ma il fornitore potrebbe chiederti ulteriori dettagli.",
        "ar": "أسرع — لكن قد يحتاج المزود إلى تفاصيل إضافية.",
        "es": "Más rápido — pero el proveedor podría pedir detalles adicionales.",
    },
    "Sign in to request a quote": {"fr": "Connectez-vous pour demander un devis", "it": "Accedi per richiedere un preventivo", "ar": "سجّل الدخول لطلب عرض أسعار", "es": "Inicia sesión para solicitar un presupuesto"},
    "Sign in to send an inquiry": {"fr": "Connectez-vous pour envoyer une demande", "it": "Accedi per inviare una richiesta", "ar": "سجّل الدخول لإرسال استفسار", "es": "Inicia sesión para enviar una consulta"},

    # ---------- Market pages ----------
    "Trusted providers across %(c)s": {
        "fr": "Des prestataires de confiance dans toute la %(c)s",
        "it": "Fornitori di fiducia in tutta %(c)s",
        "ar": "مزودون موثوقون في %(c)s",
        "es": "Proveedores de confianza en toda %(c)s",
    },
    "Halal catering, nikah photographers, henna artists, modest fashion — manually approved and ready for your next celebration.": {
        "fr": "Traiteurs halal, photographes de nikah, artistes du henné, mode pudique — validés manuellement et prêts pour votre prochaine célébration.",
        "it": "Catering halal, fotografi per nikah, artisti dell'henné, moda modesta — approvati manualmente e pronti per la tua prossima celebrazione.",
        "ar": "ضيافة حلال، مصورو نكاح، فنانات حناء، أزياء محتشمة — معتمدون يدويًا وجاهزون لاحتفالك القادم.",
        "es": "Catering halal, fotógrafos de nikah, artistas de henna, moda modesta — aprobados manualmente y listos para tu próxima celebración.",
    },
    "Souk in %(c)s": {
        "fr": "Souk en %(c)s",
        "it": "Souk in %(c)s",
        "ar": "Souk في %(c)s",
        "es": "Souk en %(c)s",
    },
    "Popular categories in %(c)s": {
        "fr": "Catégories populaires en %(c)s",
        "it": "Categorie popolari in %(c)s",
        "ar": "فئات شائعة في %(c)s",
        "es": "Categorías populares en %(c)s",
    },
    "Listings in %(c)s": {
        "fr": "Annonces en %(c)s",
        "it": "Annunci in %(c)s",
        "ar": "قوائم في %(c)s",
        "es": "Anuncios en %(c)s",
    },
    "No listings yet": {"fr": "Aucune annonce pour l'instant", "it": "Ancora nessun annuncio", "ar": "لا توجد قوائم بعد", "es": "Aún no hay anuncios"},
    "Our first providers are preparing their listings now. Come back soon.": {
        "fr": "Nos premiers prestataires préparent leurs annonces. Revenez bientôt.",
        "it": "I nostri primi fornitori stanno preparando i loro annunci. Torna presto.",
        "ar": "أول المزودين يحضرون قوائمهم الآن. عد قريبًا.",
        "es": "Nuestros primeros proveedores están preparando sus anuncios. Vuelve pronto.",
    },
    "%(count)s approved providers who serve %(name)s or cover it from a nearby base.": {
        "fr": "%(count)s prestataires validés qui couvrent %(name)s, ou qui s'y déplacent depuis une base proche.",
        "it": "%(count)s fornitori approvati che servono %(name)s o la coprono da una sede vicina.",
        "ar": "%(count)s مزودًا معتمدًا يخدمون %(name)s أو يغطونها من قاعدة قريبة.",
        "es": "%(count)s proveedores aprobados que cubren %(name)s o lo atienden desde una base cercana.",
    },
    "%(count)s listings for %(name)s": {
        "fr": "%(count)s annonces pour %(name)s",
        "it": "%(count)s annunci per %(name)s",
        "ar": "%(count)s قوائم لـ %(name)s",
        "es": "%(count)s anuncios para %(name)s",
    },
    "Providers in %(name)s": {
        "fr": "Prestataires à %(name)s",
        "it": "Fornitori a %(name)s",
        "ar": "المزودون في %(name)s",
        "es": "Proveedores en %(name)s",
    },
    "Postcode %(pc)s": {
        "fr": "Code postal %(pc)s",
        "it": "CAP %(pc)s",
        "ar": "الرمز البريدي %(pc)s",
        "es": "Código postal %(pc)s",
    },
    "No providers here yet": {"fr": "Aucun prestataire ici pour l'instant", "it": "Ancora nessun fornitore qui", "ar": "لا يوجد مزودون هنا بعد", "es": "Aún no hay proveedores aquí"},
    "We're building our provider roster in %(name)s. Check back shortly, or widen your search.": {
        "fr": "Nous constituons notre réseau de prestataires à %(name)s. Revenez bientôt ou élargissez votre recherche.",
        "it": "Stiamo costruendo la nostra rete di fornitori a %(name)s. Torna presto o amplia la ricerca.",
        "ar": "نبني شبكة المزودين لدينا في %(name)s. عد قريبًا أو وسّع بحثك.",
        "es": "Estamos construyendo nuestra red de proveedores en %(name)s. Vuelve pronto o amplía tu búsqueda.",
    },

    # ---------- Dashboard support text ----------
    "Create, edit, and publish the services or products you offer. Publishing requires approval, at least one category, and at least one image.": {
        "fr": "Créez, modifiez et publiez les services ou produits que vous proposez. La publication nécessite l'approbation, au moins une catégorie et au moins une image.",
        "it": "Crea, modifica e pubblica i servizi o prodotti che offri. La pubblicazione richiede approvazione, almeno una categoria e almeno un'immagine.",
        "ar": "أنشئ وعدّل وانشر الخدمات أو المنتجات التي تقدمها. يتطلب النشر الاعتماد وفئة واحدة على الأقل وصورة واحدة على الأقل.",
        "es": "Crea, edita y publica los servicios o productos que ofreces. La publicación requiere aprobación, al menos una categoría y al menos una imagen.",
    },
    "No inquiries yet. Publish a listing to start receiving them.": {
        "fr": "Aucune demande pour l'instant. Publiez une annonce pour commencer à en recevoir.",
        "it": "Ancora nessuna richiesta. Pubblica un annuncio per iniziare a riceverle.",
        "ar": "لا توجد استفسارات بعد. انشر قائمة لتبدأ باستقبالها.",
        "es": "Aún no hay consultas. Publica un anuncio para empezar a recibirlas.",
    },
    "No structured quote requests yet. Customers can send them from any published listing page.": {
        "fr": "Aucune demande de devis structurée pour l'instant. Les clients peuvent en envoyer depuis n'importe quelle annonce publiée.",
        "it": "Ancora nessuna richiesta di preventivo strutturata. I clienti possono inviarle da qualsiasi annuncio pubblicato.",
        "ar": "لا توجد طلبات أسعار مُنظمة بعد. يمكن للعملاء إرسالها من أي قائمة منشورة.",
        "es": "Aún no hay solicitudes de presupuesto estructuradas. Los clientes pueden enviarlas desde cualquier anuncio publicado.",
    },
    "No reviews yet. They'll appear here once customers share their experience.": {
        "fr": "Aucun avis pour l'instant. Ils apparaîtront ici dès que des clients partageront leur expérience.",
        "it": "Ancora nessuna recensione. Appariranno qui appena i clienti condivideranno la loro esperienza.",
        "ar": "لا توجد مراجعات بعد. ستظهر هنا بمجرد أن يشارك العملاء تجربتهم.",
        "es": "Aún no hay reseñas. Aparecerán aquí en cuanto los clientes compartan su experiencia.",
    },
    "Your profile is under review. We'll email you as soon as it's approved. Meanwhile, everything on this dashboard is visible to you only.": {
        "fr": "Votre profil est en cours de vérification. Nous vous écrirons dès son approbation. En attendant, tout ce qui figure sur ce tableau de bord n'est visible que par vous.",
        "it": "Il tuo profilo è in revisione. Ti scriveremo appena sarà approvato. Nel frattempo, tutto in questo pannello è visibile solo a te.",
        "ar": "جاري مراجعة ملفك. سنرسل لك بريدًا فور اعتماده. حتى ذلك الحين، كل ما في لوحة التحكم مرئي لك فقط.",
        "es": "Tu perfil está en revisión. Te escribiremos en cuanto sea aprobado. Mientras tanto, todo lo de este panel solo lo verás tú.",
    },
    "Your provider profile is currently suspended. Please contact support so we can help you restore it.": {
        "fr": "Votre profil prestataire est actuellement suspendu. Veuillez contacter le support pour que nous puissions vous aider à le rétablir.",
        "it": "Il tuo profilo fornitore è attualmente sospeso. Contatta l'assistenza per aiutarti a ripristinarlo.",
        "ar": "ملفك كمزود موقوف حاليًا. يُرجى التواصل مع الدعم لمساعدتك في استعادته.",
        "es": "Tu perfil de proveedor está suspendido actualmente. Contacta con soporte para ayudarte a restaurarlo.",
    },

    # ---------- Listing list / blockers ----------
    "Available once your provider profile is approved.": {
        "fr": "Disponible une fois votre profil prestataire approuvé.",
        "it": "Disponibile una volta approvato il tuo profilo fornitore.",
        "ar": "متاح بمجرد اعتماد ملفك كمزود.",
        "es": "Disponible una vez aprobado tu perfil de proveedor.",
    },
    "Your provider profile is awaiting approval. You can prepare drafts here, but creating and publishing new listings unlocks once you're approved.": {
        "fr": "Votre profil prestataire attend l'approbation. Vous pouvez préparer des brouillons ici, mais la création et la publication d'annonces se débloquent à l'approbation.",
        "it": "Il tuo profilo fornitore è in attesa di approvazione. Puoi preparare bozze qui, ma la creazione e la pubblicazione di nuovi annunci si sbloccano una volta approvato.",
        "ar": "ملفك كمزود في انتظار الاعتماد. يمكنك تحضير المسودات هنا، لكن إنشاء ونشر قوائم جديدة يُفتح بعد الاعتماد.",
        "es": "Tu perfil de proveedor está pendiente de aprobación. Aquí puedes preparar borradores, pero crear y publicar anuncios nuevos se desbloquea una vez aprobado.",
    },
    "Create your first listing to start appearing on event and category pages.": {
        "fr": "Créez votre première annonce pour commencer à apparaître sur les pages d'événements et de catégories.",
        "it": "Crea il tuo primo annuncio per iniziare ad apparire sulle pagine di eventi e categorie.",
        "ar": "أنشئ قائمتك الأولى لتبدأ بالظهور في صفحات الأحداث والفئات.",
        "es": "Crea tu primer anuncio para empezar a aparecer en las páginas de eventos y categorías.",
    },
    "Provider must be approved before publishing.": {
        "fr": "Le prestataire doit être validé avant de pouvoir publier.",
        "it": "Il fornitore deve essere approvato prima della pubblicazione.",
        "ar": "يجب اعتماد المزود قبل النشر.",
        "es": "El proveedor debe estar aprobado antes de publicar.",
    },
    "Listing must be saved before it can be published.": {
        "fr": "L'annonce doit être enregistrée avant de pouvoir être publiée.",
        "it": "L'annuncio deve essere salvato prima di poter essere pubblicato.",
        "ar": "يجب حفظ القائمة قبل أن تصبح جاهزة للنشر.",
        "es": "El anuncio debe guardarse antes de poder publicarse.",
    },
    "Add at least one category.": {"fr": "Ajoutez au moins une catégorie.", "it": "Aggiungi almeno una categoria.", "ar": "أضف فئة واحدة على الأقل.", "es": "Añade al menos una categoría."},
    "Add at least one image.": {"fr": "Ajoutez au moins une image.", "it": "Aggiungi almeno un'immagine.", "ar": "أضف صورة واحدة على الأقل.", "es": "Añade al menos una imagen."},
    "At least one event or category is required.": {"fr": "Au moins un événement ou une catégorie est requis.", "it": "È richiesto almeno un evento o una categoria.", "ar": "يلزم حدث أو فئة واحدة على الأقل.", "es": "Se requiere al menos un evento o categoría."},
    "At least one category is required to publish.": {"fr": "Au moins une catégorie est requise pour publier.", "it": "È richiesta almeno una categoria per pubblicare.", "ar": "يلزم فئة واحدة على الأقل للنشر.", "es": "Se requiere al menos una categoría para publicar."},
    "Select every event this listing is relevant for.": {"fr": "Sélectionnez chaque événement pertinent pour cette annonce.", "it": "Seleziona ogni evento rilevante per questo annuncio.", "ar": "اختر كل حدث ذي صلة بهذه القائمة.", "es": "Selecciona cada evento relevante para este anuncio."},

    # ---------- Pills + misc ----------
    "Verified provider": {"fr": "Prestataire vérifié", "it": "Fornitore verificato", "ar": "مزود موثّق", "es": "Proveedor verificado"},
    "On Souk since %(year)s": {"fr": "Sur Souk depuis %(year)s", "it": "Su Souk dal %(year)s", "ar": "على Souk منذ %(year)s", "es": "En Souk desde %(year)s"},
    "View your public page →": {"fr": "Voir votre page publique →", "it": "Vedi la tua pagina pubblica →", "ar": "عرض صفحتك العامة →", "es": "Ver tu página pública →"},
    "Leave and come back": {"fr": "Partir et revenir", "it": "Lascia e torna", "ar": "اخرج وارجع", "es": "Salir y volver"},
    "Provider": {"fr": "Prestataire", "it": "Fornitore", "ar": "المزود", "es": "Proveedor"},
    "Specific event": {"fr": "Événement spécifique", "it": "Evento specifico", "ar": "حدث محدد", "es": "Evento específico"},
    "Event hub": {"fr": "Famille d'événements", "it": "Gruppo di eventi", "ar": "مجموعة أحداث", "es": "Grupo de eventos"},

    # ---------- Empty state support ----------
    "Providers will start publishing listings for this event soon. In the meantime, explore related events or categories.": {
        "fr": "Les prestataires commenceront bientôt à publier pour cet événement. En attendant, explorez les événements ou catégories proches.",
        "it": "I fornitori inizieranno presto a pubblicare per questo evento. Nel frattempo, esplora eventi o categorie simili.",
        "ar": "سيبدأ المزودون بنشر قوائم لهذا الحدث قريبًا. في الأثناء، استكشف أحداثًا أو فئات مشابهة.",
        "es": "Los proveedores pronto empezarán a publicar para este evento. Mientras tanto, explora eventos o categorías similares.",
    },
    "Providers will publish listings in this category soon. Browse events or related categories in the meantime.": {
        "fr": "Les prestataires publieront bientôt dans cette catégorie. Parcourez les événements ou catégories liées en attendant.",
        "it": "I fornitori pubblicheranno presto in questa categoria. Nel frattempo esplora eventi o categorie correlate.",
        "ar": "سينشر المزودون في هذه الفئة قريبًا. في الأثناء تصفح الأحداث أو الفئات ذات الصلة.",
        "es": "Los proveedores pronto publicarán en esta categoría. Mientras tanto explora eventos o categorías relacionadas.",
    },
    "No listings yet.": {"fr": "Aucune annonce pour l'instant.", "it": "Ancora nessun annuncio.", "ar": "لا توجد قوائم بعد.", "es": "Aún no hay anuncios."},
    "This provider hasn't published any listings yet. Check back soon — or reach out directly using the contact details on the left.": {
        "fr": "Ce prestataire n'a pas encore publié d'annonce. Revenez bientôt — ou contactez-le directement via les coordonnées à gauche.",
        "it": "Questo fornitore non ha ancora pubblicato annunci. Torna presto — o contattalo direttamente usando i recapiti a sinistra.",
        "ar": "لم ينشر هذا المزود قوائم بعد. عُد قريبًا — أو تواصل مباشرة عبر بيانات التواصل على اليسار.",
        "es": "Este proveedor aún no ha publicado anuncios. Vuelve pronto — o contacta directamente usando los datos de la izquierda.",
    },

    # ======================================================================
    # M9.3 — repositioning (home hero, universes, themed browse, nav, CTAs)
    # ======================================================================
    "Local marketplace for Islamic events and the Arab-Maghrebi world": {
        "fr": "La place de marché locale pour les événements islamiques et le monde arabo-maghrébin",
        "it": "Il marketplace locale per gli eventi islamici e il mondo arabo-maghrebino",
        "ar": "السوق المحلي لفعاليات المسلمين والعالم العربي والمغاربي",
        "es": "El mercado local para eventos islámicos y el mundo árabe-magrebí",
    },
    "Local marketplace · Islamic events · Arab & Maghrebi world": {
        "fr": "Marketplace locale · Événements islamiques · Monde arabo-maghrébin",
        "it": "Marketplace locale · Eventi islamici · Mondo arabo-maghrebino",
        "ar": "سوق محلي · فعاليات إسلامية · العالم العربي والمغاربي",
        "es": "Mercado local · Eventos islámicos · Mundo árabe-magrebí",
    },
    "Find nearby products and services for your Islamic events.": {
        "fr": "Trouvez près de chez vous les produits et services pour vos événements islamiques.",
        "it": "Trova vicino a te prodotti e servizi per i tuoi eventi islamici.",
        "ar": "اعثر قريبًا منك على المنتجات والخدمات لمناسباتك الإسلامية.",
        "es": "Encuentra cerca de ti productos y servicios para tus eventos islámicos.",
    },
    "From Moroccan sweets to nikah catering, henna artists to Eid gifting — discover the Moroccan, Algerian, Tunisian and Oriental universes, close to home.": {
        "fr": "Des pâtisseries marocaines aux traiteurs de nikah, des artistes du henné aux coffrets d'Eid — découvrez les univers marocain, algérien, tunisien et oriental, à deux pas de chez vous.",
        "it": "Dai dolci marocchini al catering per nikah, dagli artisti dell'henné ai regali di Eid — scopri gli universi marocchino, algerino, tunisino e orientale, vicino a casa.",
        "ar": "من الحلويات المغربية إلى ضيافة النكاح، ومن فنانات الحناء إلى هدايا العيد — اكتشف العوالم المغربية والجزائرية والتونسية والمشرقية قريبًا منك.",
        "es": "De los dulces marroquíes al catering de nikah, de las artistas de henna a los regalos de Eid — descubre los universos marroquí, argelino, tunecino y oriental, cerca de ti.",
    },

    "By event": {"fr": "Par événement", "it": "Per evento", "ar": "حسب المناسبة", "es": "Por evento"},
    "By category": {"fr": "Par catégorie", "it": "Per categoria", "ar": "حسب الفئة", "es": "Por categoría"},
    "Near you": {"fr": "Près de chez vous", "it": "Vicino a te", "ar": "قريبًا منك", "es": "Cerca de ti"},
    "Offer a service": {"fr": "Proposer un service", "it": "Proponi un servizio", "ar": "اعرض خدمة", "es": "Ofrecer un servicio"},
    "Offer a product or service": {
        "fr": "Proposer un produit ou un service",
        "it": "Proponi un prodotto o servizio",
        "ar": "اعرض منتجًا أو خدمة",
        "es": "Ofrecer un producto o servicio",
    },

    "Popular now": {"fr": "Populaires", "it": "Popolari", "ar": "الأكثر رواجًا", "es": "Populares"},
    "Moroccan sweets": {"fr": "Pâtisseries marocaines", "it": "Dolci marocchini", "ar": "حلويات مغربية", "es": "Dulces marroquíes"},
    "Halal catering": {"fr": "Traiteurs halal", "it": "Catering halal", "ar": "ضيافة حلال", "es": "Catering halal"},
    "Henna & beauty": {"fr": "Henné & beauté", "it": "Henné & bellezza", "ar": "الحناء والتجميل", "es": "Henna y belleza"},
    "Nikah & wedding": {"fr": "Nikah & mariage", "it": "Nikah & matrimonio", "ar": "النكاح والزفاف", "es": "Nikah y boda"},
    "Islamic books": {"fr": "Livres islamiques", "it": "Libri islamici", "ar": "كتب إسلامية", "es": "Libros islámicos"},
    "Prayer essentials": {"fr": "Produits de prière", "it": "Essenziali per la preghiera", "ar": "مستلزمات الصلاة", "es": "Esenciales para la oración"},

    "Find your universe": {"fr": "Trouvez votre univers", "it": "Trova il tuo universo", "ar": "اكتشف عالمك", "es": "Descubre tu universo"},
    "The Arab and Maghrebi world, curated.": {
        "fr": "Le monde arabo-maghrébin, soigneusement sélectionné.",
        "it": "Il mondo arabo-maghrebino, selezionato con cura.",
        "ar": "العالم العربي والمغاربي، منتقى بعناية.",
        "es": "El mundo árabe-magrebí, cuidadosamente seleccionado.",
    },
    "Moroccan sweets, Algerian catering, Tunisian pastry, Oriental gifting — discover providers who live these traditions, close to home.": {
        "fr": "Pâtisseries marocaines, traiteur algérien, sucreries tunisiennes, coffrets orientaux — découvrez des prestataires qui vivent ces traditions, près de chez vous.",
        "it": "Dolci marocchini, catering algerino, pasticceria tunisina, regali orientali — scopri fornitori che vivono queste tradizioni, vicino a casa.",
        "ar": "حلويات مغربية، ضيافة جزائرية، حلويات تونسية، هدايا مشرقية — اكتشف مزودين يعيشون هذه التقاليد قريبًا منك.",
        "es": "Dulces marroquíes, catering argelino, repostería tunecina, regalos orientales — descubre proveedores que viven estas tradiciones, cerca de ti.",
    },
    "Shop by need": {"fr": "Parcourir par besoin", "it": "Sfoglia per esigenza", "ar": "تصفح حسب الحاجة", "es": "Buscar por necesidad"},
    "What are you looking for today?": {
        "fr": "Que cherchez-vous aujourd'hui ?",
        "it": "Cosa stai cercando oggi?",
        "ar": "ما الذي تبحث عنه اليوم؟",
        "es": "¿Qué buscas hoy?",
    },
    "Direct shortcuts to the most-searched categories — tap, scroll, decide.": {
        "fr": "Des raccourcis directs vers les catégories les plus recherchées — cliquez, parcourez, décidez.",
        "it": "Scorciatoie dirette alle categorie più cercate — tocca, scorri, decidi.",
        "ar": "اختصارات مباشرة إلى أكثر الفئات بحثًا — اضغط، تصفح، قرر.",
        "es": "Atajos directos a las categorías más buscadas — toca, desplaza, decide.",
    },
    "Universe": {"fr": "Univers", "it": "Universo", "ar": "عالم", "es": "Universo"},
    "Moroccan world": {"fr": "Univers marocain", "it": "Universo marocchino", "ar": "العالم المغربي", "es": "Universo marroquí"},
    "Algerian world": {"fr": "Univers algérien", "it": "Universo algerino", "ar": "العالم الجزائري", "es": "Universo argelino"},
    "Tunisian world": {"fr": "Univers tunisien", "it": "Universo tunisino", "ar": "العالم التونسي", "es": "Universo tunecino"},
    "Oriental world": {"fr": "Univers oriental", "it": "Universo orientale", "ar": "العالم المشرقي", "es": "Universo oriental"},
    "Mint tea, tagines, Moroccan sweets, and traditional attire.": {
        "fr": "Thé à la menthe, tagines, pâtisseries marocaines et tenues traditionnelles.",
        "it": "Tè alla menta, tajine, dolci marocchini e abiti tradizionali.",
        "ar": "شاي بالنعناع، طاجين، حلويات مغربية وأزياء تقليدية.",
        "es": "Té con menta, tajines, dulces marroquíes y trajes tradicionales.",
    },
    "Couscous, wedding catering, and family celebration traditions.": {
        "fr": "Couscous, traiteur de mariage et traditions familiales de fête.",
        "it": "Cous cous, catering per matrimoni e tradizioni familiari di festa.",
        "ar": "كسكس، ضيافة الأعراس، وتقاليد الاحتفال العائلية.",
        "es": "Cuscús, catering de boda y tradiciones familiares de celebración.",
    },
    "Pâtisseries, baklava, and refined hosting traditions.": {
        "fr": "Pâtisseries, baklava et traditions d'accueil raffinées.",
        "it": "Pasticceria, baklava e raffinate tradizioni di ospitalità.",
        "ar": "حلويات وبقلاوة وتقاليد ضيافة راقية.",
        "es": "Repostería, baklava y refinadas tradiciones de hospitalidad.",
    },
    "Spices, dates, Khaleeji attire, and ceremonial gifting.": {
        "fr": "Épices, dattes, tenues khaleeji et coffrets cérémoniels.",
        "it": "Spezie, datteri, abiti khaleeji e regali cerimoniali.",
        "ar": "بهارات وتمور وأزياء خليجية وهدايا احتفالية.",
        "es": "Especias, dátiles, trajes khaleeji y regalos ceremoniales.",
    },

    # ------------------------------------------------------------------
    # M10 — dedicated universe hubs (/univers/<slug>/).
    # Hero headlines + subtitles + longer editorials per universe, plus
    # reusable chrome (breadcrumb "Home", chip-row titles, empty state).
    # ------------------------------------------------------------------
    "Moroccan universe": {"fr": "Univers marocain", "it": "Universo marocchino", "ar": "العالم المغربي", "es": "Universo marroquí"},
    "Algerian universe": {"fr": "Univers algérien", "it": "Universo algerino", "ar": "العالم الجزائري", "es": "Universo argelino"},
    "Tunisian universe": {"fr": "Univers tunisien", "it": "Universo tunisino", "ar": "العالم التونسي", "es": "Universo tunecino"},
    "Oriental universe": {"fr": "Univers oriental", "it": "Universo orientale", "ar": "العالم المشرقي", "es": "Universo oriental"},

    "The Moroccan universe — from mint tea to walima.": {
        "fr": "L'univers marocain — du thé à la menthe à la walima.",
        "it": "L'universo marocchino — dal tè alla menta alla walima.",
        "ar": "العالم المغربي — من الشاي بالنعناع إلى الوليمة.",
        "es": "El universo marroquí — del té con menta a la walima.",
    },
    "The Algerian universe — family tables, big welcomes.": {
        "fr": "L'univers algérien — tables familiales, grand accueil.",
        "it": "L'universo algerino — tavole di famiglia, accoglienza generosa.",
        "ar": "العالم الجزائري — موائد العائلة وحفاوة الضيافة.",
        "es": "El universo argelino — mesas familiares, acogida generosa.",
    },
    "The Tunisian universe — refined sweets, gentle hospitality.": {
        "fr": "L'univers tunisien — douceurs raffinées, hospitalité délicate.",
        "it": "L'universo tunisino — dolci raffinati, ospitalità delicata.",
        "ar": "العالم التونسي — حلويات راقية وضيافة رقيقة.",
        "es": "El universo tunecino — dulces refinados, hospitalidad delicada.",
    },
    "The Oriental universe — spices, dates, and refined gifting.": {
        "fr": "L'univers oriental — épices, dattes et coffrets raffinés.",
        "it": "L'universo orientale — spezie, datteri e regali raffinati.",
        "ar": "العالم المشرقي — بهارات وتمور وهدايا راقية.",
        "es": "El universo oriental — especias, dátiles y regalos refinados.",
    },

    "Pâtisseries marocaines, traiteurs, caftans, henné et décor inspirés du Maroc — choisis chez des prestataires qui vivent la tradition.": {
        "fr": "Pâtisseries marocaines, traiteurs, caftans, henné et décor inspirés du Maroc — choisis chez des prestataires qui vivent la tradition.",
        "it": "Pasticceria marocchina, catering, caftani, henné e decorazioni ispirate al Marocco — scelti presso fornitori che vivono la tradizione.",
        "ar": "حلويات مغربية، ضيافة، قفاطين، حناء وديكور مستوحى من المغرب — من مزودين يعيشون التقاليد.",
        "es": "Pastelería marroquí, catering, caftanes, henna y decoración inspirada en Marruecos — elegidos entre proveedores que viven la tradición.",
    },
    "Couscous, gâteaux algériens, robes traditionnelles, accueil familial — trouvez des prestataires qui font honneur à l'hospitalité algérienne.": {
        "fr": "Couscous, gâteaux algériens, robes traditionnelles, accueil familial — trouvez des prestataires qui font honneur à l'hospitalité algérienne.",
        "it": "Cous cous, dolci algerini, abiti tradizionali, accoglienza familiare — trova fornitori che onorano l'ospitalità algerina.",
        "ar": "كسكس، حلويات جزائرية، فساتين تقليدية وحفاوة عائلية — مزودون يكرّمون الضيافة الجزائرية.",
        "es": "Cuscús, dulces argelinos, vestidos tradicionales, acogida familiar — encuentra proveedores que honran la hospitalidad argelina.",
    },
    "Pâtisseries, baklava, cadeaux et décor inspirés de la Tunisie — des prestataires attachés au savoir-faire tunisien.": {
        "fr": "Pâtisseries, baklava, cadeaux et décor inspirés de la Tunisie — des prestataires attachés au savoir-faire tunisien.",
        "it": "Pasticceria, baklava, regali e decorazioni ispirati alla Tunisia — fornitori legati al saper fare tunisino.",
        "ar": "حلويات، بقلاوة، هدايا وديكور مستوحى من تونس — مزودون يحرصون على الحرفة التونسية.",
        "es": "Repostería, baklava, regalos y decoración inspirada en Túnez — proveedores comprometidos con el saber hacer tunecino.",
    },
    "Épices, dattes, tenues khaleeji, parfums oud et coffrets cérémoniels — l'Orient pour vos événements les plus importants.": {
        "fr": "Épices, dattes, tenues khaleeji, parfums oud et coffrets cérémoniels — l'Orient pour vos événements les plus importants.",
        "it": "Spezie, datteri, abiti khaleeji, profumi oud e regali cerimoniali — l'Oriente per i tuoi eventi più importanti.",
        "ar": "بهارات، تمور، أزياء خليجية، عطور عود وهدايا احتفالية — المشرق لأهم مناسباتكم.",
        "es": "Especias, dátiles, trajes khaleeji, perfumes oud y regalos ceremoniales — el Oriente para tus eventos más importantes.",
    },

    "The Moroccan table speaks in mint tea, warm spices, and soft threads of gold. Our Moroccan universe gathers bakers, caterers, caftan tailors, henna artists, and decorators who carry that heritage forward — curated so your next celebration feels authentic, not generic.": {
        "fr": "La table marocaine parle par le thé à la menthe, les épices chaleureuses et de fins fils d'or. Notre univers marocain réunit pâtissiers, traiteurs, stylistes de caftans, artistes du henné et décorateurs qui perpétuent cet héritage — choisis pour que votre prochaine célébration soit authentique, pas générique.",
        "it": "La tavola marocchina parla di tè alla menta, spezie calde e fili sottili d'oro. Il nostro universo marocchino riunisce pasticceri, chef, sarti di caftani, artiste di henné e decoratori che portano avanti quel patrimonio — selezionati perché la tua prossima festa sia autentica, non generica.",
        "ar": "المائدة المغربية تنطق بالشاي بالنعناع والبهارات الدافئة وخيوط الذهب الرفيعة. يجمع عالمنا المغربي خبازين وطهاة وخياطي القفاطين وفناني الحناء والمزينين لنقل هذا التراث — مختارين ليكون احتفالك القادم أصيلًا لا نمطيًا.",
        "es": "La mesa marroquí habla con té de menta, especias cálidas y finos hilos de oro. Nuestro universo marroquí reúne pasteleros, catering, sastres de caftanes, artistas de henna y decoradores que llevan ese legado — seleccionados para que tu próxima celebración se sienta auténtica, no genérica.",
    },
    "The Algerian celebration is generous, unhurried, rooted in family. This universe brings together caterers of couscous and mechoui, pastry chefs of baklawa and makrout, tailors of karakou and chedda, and hosting experts who know how to welcome a room full of guests.": {
        "fr": "La fête algérienne est généreuse, sans précipitation, profondément familiale. Cet univers rassemble traiteurs de couscous et méchoui, pâtissiers de baklawa et makrout, couturiers de karakou et chedda, et experts de l'accueil qui savent recevoir une salle entière.",
        "it": "La festa algerina è generosa, senza fretta, profondamente familiare. Questo universo riunisce chef di cous cous e mechoui, pasticceri di baklawa e makrout, sarti di karakou e chedda, ed esperti dell'accoglienza che sanno ricevere una sala intera.",
        "ar": "الاحتفال الجزائري كريم، متأنٍ، عائلي الطابع. يجمع هذا العالم طهاة الكسكس والمشوي، وحلوانيي البقلاوة والمقروط، وخياطي القراقو والشدّة، وخبراء الاستقبال القادرين على احتضان قاعة بأكملها.",
        "es": "La celebración argelina es generosa, sin prisas, profundamente familiar. Este universo reúne caterings de cuscús y méchoui, pasteleros de baklawa y makrout, sastres de karakou y chedda, y expertos en recepción que saben acoger a una sala entera.",
    },
    "Tunisian celebrations turn sweetness into an art form: baklava nests, samsa, kaak warka, orange-blossom everything. This universe gathers pastry specialists, gift-box curators, caterers and decorators whose craft carries the Tunisian eye for detail.": {
        "fr": "Les célébrations tunisiennes font de la douceur un art : nids de baklava, samsa, kaak warka, tout à la fleur d'oranger. Cet univers rassemble pâtissiers spécialisés, créateurs de coffrets, traiteurs et décorateurs dont le savoir-faire porte le sens tunisien du détail.",
        "it": "Le celebrazioni tunisine trasformano la dolcezza in arte: nidi di baklava, samsa, kaak warka, tutto al fiore d'arancio. Questo universo riunisce specialisti di pasticceria, curatori di cofanetti regalo, catering e decoratori la cui arte porta lo sguardo tunisino per il dettaglio.",
        "ar": "تجعل الاحتفالات التونسية من الحلاوة فنًا: أعشاش البقلاوة، السمسة، كعك الورقة، وكل شيء معطر بزهر البرتقال. يجمع هذا العالم اختصاصيي الحلويات ومصممي العلب والطهاة والمزينين الذين تحمل حرفتهم الذوق التونسي للتفاصيل.",
        "es": "Las celebraciones tunecinas convierten la dulzura en arte: nidos de baklava, samsa, kaak warka, todo con azahar. Este universo reúne especialistas en pastelería, creadores de cajas regalo, catering y decoradores cuyo oficio lleva la mirada tunecina para el detalle.",
    },
    "From the souqs of the Gulf to Levantine hospitality, the Oriental universe is built around abundance and refinement: oud perfumes, premium dates, khaleeji abayas, and gift boxes made to be passed from host to guest. Curated for the big, formal moments.": {
        "fr": "Des souks du Golfe à l'hospitalité levantine, l'univers oriental est bâti sur l'abondance et le raffinement : parfums oud, dattes d'exception, abayas khaleeji et coffrets pensés pour passer de l'hôte à l'invité. Choisi pour les grandes occasions formelles.",
        "it": "Dai souq del Golfo all'ospitalità levantina, l'universo orientale è costruito sull'abbondanza e la raffinatezza: profumi oud, datteri premium, abaya khaleeji e cofanetti pensati per passare dall'ospite all'invitato. Selezionato per i grandi momenti formali.",
        "ar": "من أسواق الخليج إلى ضيافة بلاد الشام، يقوم العالم المشرقي على الوفرة والرقي: عطور العود، التمور الفاخرة، العباءات الخليجية، وهدايا تُمرَّر من المضيف إلى الضيف. مختار للمناسبات الكبرى.",
        "es": "De los zocos del Golfo a la hospitalidad levantina, el universo oriental se construye sobre la abundancia y el refinamiento: perfumes oud, dátiles premium, abayas khaleeji y cajas regalo pensadas para pasar del anfitrión al invitado. Seleccionado para los grandes momentos formales.",
    },

    "Curated categories": {"fr": "Catégories sélectionnées", "it": "Categorie selezionate", "ar": "فئات منتقاة", "es": "Categorías seleccionadas"},
    "What to explore": {"fr": "À explorer", "it": "Da esplorare", "ar": "ما يستحق الاكتشاف", "es": "Para explorar"},
    "Popular events for this universe": {
        "fr": "Événements phares de cet univers",
        "it": "Eventi popolari di questo universo",
        "ar": "المناسبات المميزة في هذا العالم",
        "es": "Eventos destacados de este universo",
    },
    "Manually vetted providers": {
        "fr": "Prestataires vérifiés manuellement",
        "it": "Fornitori verificati manualmente",
        "ar": "مزودون مدققون يدويًا",
        "es": "Proveedores verificados manualmente",
    },
    "Close to home": {"fr": "Près de chez vous", "it": "Vicino a te", "ar": "قريب منك", "es": "Cerca de ti"},
    "Popular in Belgium": {"fr": "Populaire en Belgique", "it": "Popolare in Belgio", "ar": "الأكثر رواجًا في بلجيكا", "es": "Popular en Bélgica"},
    "Explore the Belgium market": {
        "fr": "Explorer le marché belge",
        "it": "Esplora il mercato belga",
        "ar": "استكشف السوق البلجيكي",
        "es": "Explorar el mercado belga",
    },
    "Keep exploring": {"fr": "Continuez à explorer", "it": "Continua a esplorare", "ar": "واصل الاكتشاف", "es": "Sigue explorando"},
    "The other universes": {"fr": "Les autres univers", "it": "Gli altri universi", "ar": "العوالم الأخرى", "es": "Los otros universos"},
    "Universe coming to life": {
        "fr": "Univers en cours de constitution",
        "it": "Universo in via di creazione",
        "ar": "عالم قيد التكوين",
        "es": "Universo en construcción",
    },
    "Our first providers for this universe are preparing their listings. Join as a provider to be among the first to appear here.": {
        "fr": "Nos premiers prestataires de cet univers préparent leurs annonces. Devenez prestataire pour figurer parmi les premiers ici.",
        "it": "I nostri primi fornitori di questo universo stanno preparando gli annunci. Iscriviti come fornitore per essere tra i primi qui.",
        "ar": "يُعدّ مزودونا الأوائل لهذا العالم إعلاناتهم. انضم بصفتك مزودًا لتكون من الأوائل هنا.",
        "es": "Nuestros primeros proveedores de este universo están preparando sus anuncios. Únete como proveedor para estar entre los primeros aquí.",
    },

    # -------------------------------------------------------------------------
    # M10.5 — marketplace feed UX, universe tagging, city-first discovery.
    # Covers home "browse by city" + "popular near you", universe-hub
    # product/service split + city strip, search quick-filter strip.
    # -------------------------------------------------------------------------
    "Browse by city": {"fr": "Parcourir par ville", "it": "Sfoglia per città", "ar": "تصفح حسب المدينة", "es": "Buscar por ciudad"},
    "Wherever you're based in Belgium.": {
        "fr": "Où que vous soyez en Belgique.",
        "it": "Ovunque tu sia in Belgio.",
        "ar": "أينما كنت في بلجيكا.",
        "es": "Estés donde estés en Bélgica.",
    },
    "Tap a city to see providers who cover it — from Brussels and Antwerp to Liège, Ghent and Charleroi.": {
        "fr": "Cliquez sur une ville pour voir les prestataires qui la couvrent — de Bruxelles à Anvers, Liège, Gand et Charleroi.",
        "it": "Tocca una città per vedere i fornitori che la coprono — da Bruxelles ad Anversa, Liegi, Gand e Charleroi.",
        "ar": "اضغط على مدينة لرؤية المزودين الذين يخدمونها — من بروكسل وأنتويرب إلى لييج وغنت وشارلوروا.",
        "es": "Toca una ciudad para ver proveedores que la cubren — de Bruselas a Amberes, Lieja, Gante y Charleroi.",
    },
    "Popular near you": {"fr": "Populaire près de chez vous", "it": "Popolare vicino a te", "ar": "الأكثر رواجًا بالقرب منك", "es": "Popular cerca de ti"},
    "Fresh picks around Brussels.": {
        "fr": "Sélection du moment autour de Bruxelles.",
        "it": "Selezione del momento intorno a Bruxelles.",
        "ar": "اختيارات جديدة حول بروكسل.",
        "es": "Selección del momento en Bruselas.",
    },
    "A fast peek at what buyers in Brussels are browsing this week.": {
        "fr": "Un aperçu rapide de ce que les acheteurs de Bruxelles consultent cette semaine.",
        "it": "Uno sguardo veloce a ciò che gli acquirenti a Bruxelles stanno sfogliando questa settimana.",
        "ar": "نظرة سريعة على ما يتصفحه المشترون في بروكسل هذا الأسبوع.",
        "es": "Un vistazo rápido a lo que los compradores en Bruselas están explorando esta semana.",
    },
    "See all in Belgium": {"fr": "Tout voir en Belgique", "it": "Vedi tutto in Belgio", "ar": "عرض كل شيء في بلجيكا", "es": "Ver todo en Bélgica"},
    "Where do you need it?": {"fr": "Où en avez-vous besoin ?", "it": "Dove ti serve?", "ar": "أين تحتاجه؟", "es": "¿Dónde lo necesitas?"},
    "Shop now": {"fr": "Achetez maintenant", "it": "Acquista ora", "ar": "تسوق الآن", "es": "Compra ahora"},
    "Products to buy": {"fr": "Produits à acheter", "it": "Prodotti da comprare", "ar": "منتجات للشراء", "es": "Productos para comprar"},
    "All products": {"fr": "Tous les produits", "it": "Tutti i prodotti", "ar": "كل المنتجات", "es": "Todos los productos"},
    "Book a professional": {"fr": "Réservez un professionnel", "it": "Prenota un professionista", "ar": "احجز محترفًا", "es": "Reserva un profesional"},
    "Services to book": {"fr": "Services à réserver", "it": "Servizi da prenotare", "ar": "خدمات للحجز", "es": "Servicios para reservar"},
    "All services": {"fr": "Tous les services", "it": "Tutti i servizi", "ar": "كل الخدمات", "es": "Todos los servicios"},

    # ---------------------------------------------------------------------
    # M11 — listing detail + provider storefront + city memory.
    # ---------------------------------------------------------------------
    "Storefront": {"fr": "Boutique", "it": "Negozio", "ar": "المتجر", "es": "Tienda"},
    "Typical reply time": {"fr": "Temps de réponse habituel", "it": "Tempo di risposta tipico", "ar": "وقت الرد المعتاد", "es": "Tiempo de respuesta habitual"},
    "About this provider": {"fr": "À propos de ce prestataire", "it": "Informazioni sul fornitore", "ar": "حول هذا المزود", "es": "Sobre este proveedor"},
    "No description provided yet.": {
        "fr": "Aucune description renseignée pour le moment.",
        "it": "Nessuna descrizione disponibile.",
        "ar": "لم يُقدَّم وصف بعد.",
        "es": "Aún no se ha añadido una descripción.",
    },
    "Same provider": {"fr": "Même prestataire", "it": "Stesso fornitore", "ar": "المزود نفسه", "es": "Mismo proveedor"},
    "Visit storefront": {"fr": "Visiter la boutique", "it": "Visita il negozio", "ar": "زيارة المتجر", "es": "Visitar tienda"},
    "Same universe": {"fr": "Même univers", "it": "Stesso universo", "ar": "العالم ذاته", "es": "Mismo universo"},
    "Similar in this universe": {
        "fr": "Similaires dans cet univers",
        "it": "Simili in questo universo",
        "ar": "مماثل في هذا العالم",
        "es": "Similares en este universo",
    },
    "All in this universe": {
        "fr": "Tout voir dans cet univers",
        "it": "Tutto in questo universo",
        "ar": "عرض كل شيء في هذا العالم",
        "es": "Ver todo en este universo",
    },
    "For this moment": {"fr": "Pour cette occasion", "it": "Per questo momento", "ar": "لهذه المناسبة", "es": "Para este momento"},
    "All providers for this event": {
        "fr": "Tous les prestataires pour cet événement",
        "it": "Tutti i fornitori per questo evento",
        "ar": "جميع المزودين لهذه المناسبة",
        "es": "Todos los proveedores para este evento",
    },
    "Same area": {"fr": "Même zone", "it": "Stessa zona", "ar": "المنطقة ذاتها", "es": "Misma zona"},
    "Change city": {"fr": "Changer de ville", "it": "Cambia città", "ar": "تغيير المدينة", "es": "Cambiar ciudad"},
    "Products": {"fr": "Produits", "it": "Prodotti", "ar": "منتجات", "es": "Productos"},
    "Services": {"fr": "Services", "it": "Servizi", "ar": "خدمات", "es": "Servicios"},
    "Service areas": {"fr": "Zones desservies", "it": "Zone di servizio", "ar": "مناطق الخدمة", "es": "Zonas de servicio"},

    # ---------------------------------------------------------------------
    # M11.5 — search city-memory chip + provider storefront cover +
    # universe self-tagging copy.
    # ---------------------------------------------------------------------
    "remembered": {"fr": "mémorisée", "it": "ricordata", "ar": "محفوظة", "es": "recordada"},
    "Remove this remembered filter just for this search": {
        "fr": "Retirer ce filtre mémorisé uniquement pour cette recherche",
        "it": "Rimuovi questo filtro ricordato solo per questa ricerca",
        "ar": "إزالة هذا الفلتر المحفوظ لهذا البحث فقط",
        "es": "Quitar este filtro recordado solo para esta búsqueda",
    },
    "Cultural universes you fit into": {
        "fr": "Univers culturels qui vous correspondent",
        "it": "Universi culturali a cui appartieni",
        "ar": "العوالم الثقافية التي تنتمي إليها",
        "es": "Universos culturales que te representan",
    },
    "Pick one or two. This is how buyers find you when browsing the Moroccan, Algerian, Tunisian or Oriental hubs. Leave blank if your business is universe-agnostic.": {
        "fr": "Choisissez-en un ou deux. C'est ainsi que les acheteurs vous trouvent dans les univers marocain, algérien, tunisien ou oriental. Laissez vide si votre activité est universelle.",
        "it": "Scegline uno o due. È così che gli acquirenti ti trovano negli universi marocchino, algerino, tunisino od orientale. Lascia vuoto se la tua attività è universale.",
        "ar": "اختر واحدًا أو اثنين. هكذا يجدك المشترون عند تصفح العوالم المغربية، الجزائرية، التونسية أو المشرقية. اتركه فارغًا إذا كان نشاطك غير محدد.",
        "es": "Elige uno o dos. Así es como los compradores te encuentran al explorar los universos marroquí, argelino, tunecino u oriental. Déjalo en blanco si tu negocio no se ajusta a ninguno.",
    },
    "Cultural universes": {"fr": "Univers culturels", "it": "Universi culturali", "ar": "العوالم الثقافية", "es": "Universos culturales"},
    "Tag this listing with one or two cultural universes. Buyers browsing the Moroccan, Algerian, Tunisian or Oriental hubs will see it surface there. Leave blank to use your business-level setting.": {
        "fr": "Associez cette annonce à un ou deux univers culturels. Les acheteurs qui explorent les univers marocain, algérien, tunisien ou oriental la verront apparaître. Laissez vide pour utiliser le réglage de votre activité.",
        "it": "Associa questo annuncio a uno o due universi culturali. Gli acquirenti che esplorano gli universi marocchino, algerino, tunisino od orientale lo vedranno qui. Lascia vuoto per usare l'impostazione della tua attività.",
        "ar": "اربط هذا الإعلان بواحد أو اثنين من العوالم الثقافية. سيظهر للمشترين الذين يتصفحون العوالم المغربية، الجزائرية، التونسية أو المشرقية. اتركه فارغًا لاستخدام إعداد نشاطك.",
        "es": "Asocia este anuncio a uno o dos universos culturales. Los compradores que exploran los universos marroquí, argelino, tunecino u oriental lo verán aquí. Déjalo en blanco para usar el ajuste de tu negocio.",
    },
    "Optional. Wide hero image shown on your public storefront — 1600×800 or larger looks best. You can change this anytime.": {
        "fr": "Optionnel. Bannière large affichée sur votre boutique publique — 1600×800 ou plus pour un meilleur rendu. Modifiable à tout moment.",
        "it": "Opzionale. Immagine hero ampia mostrata sulla tua vetrina pubblica — 1600×800 o più grande per un risultato migliore. Modificabile in qualsiasi momento.",
        "ar": "اختياري. صورة عريضة تُعرض على متجرك العام — 1600×800 أو أكبر تعطي أفضل نتيجة. يمكن تغييرها في أي وقت.",
        "es": "Opcional. Imagen hero amplia mostrada en tu tienda pública — 1600×800 o mayor para mejor resultado. Editable en cualquier momento.",
    },

    # ---------------------------------------------------------------------
    # M11.6 — premium reset: navbar location chip + Pexels copy.
    # ---------------------------------------------------------------------
    "Search Souk": {"fr": "Rechercher sur Souk", "it": "Cerca su Souk", "ar": "ابحث في سوق", "es": "Buscar en Souk"},
    "Set your location": {"fr": "Définissez votre position", "it": "Imposta la tua posizione", "ar": "حدد موقعك", "es": "Establece tu ubicación"},
    "Use my current location": {"fr": "Utiliser ma position actuelle", "it": "Usa la mia posizione", "ar": "استخدام موقعي الحالي", "es": "Usar mi ubicación actual"},
    "Locating…": {"fr": "Localisation…", "it": "Localizzazione…", "ar": "جارٍ التحديد…", "es": "Localizando…"},
    "Or pick a city": {"fr": "Ou choisissez une ville", "it": "O scegli una città", "ar": "أو اختر مدينة", "es": "O elige una ciudad"},
    "Clear my location": {"fr": "Effacer ma position", "it": "Cancella la mia posizione", "ar": "مسح موقعي", "es": "Borrar mi ubicación"},
    "Location refused — you can pick a city below.": {
        "fr": "Position refusée — vous pouvez choisir une ville ci-dessous.",
        "it": "Posizione rifiutata — puoi scegliere una città qui sotto.",
        "ar": "تم رفض الموقع — يمكنك اختيار مدينة بالأسفل.",
        "es": "Ubicación rechazada — puedes elegir una ciudad debajo.",
    },
    "Available as": {"fr": "Disponible en", "it": "Disponibile come", "ar": "متاح بصيغة", "es": "Disponible como"},
    "Languages": {"fr": "Langues", "it": "Lingue", "ar": "اللغات", "es": "Idiomas"},
    "Typical reply time": {"fr": "Temps de réponse habituel", "it": "Tempo di risposta tipico", "ar": "وقت الرد المعتاد", "es": "Tiempo de respuesta habitual"},

    # ---------------------------------------------------------------------
    # M11.8 — flag row + detected-city ribbon note.
    # ---------------------------------------------------------------------
    "Universes": {"fr": "Univers", "it": "Universi", "ar": "العوالم", "es": "Universos"},
    "Moroccan": {"fr": "Marocain", "it": "Marocchino", "ar": "مغربي", "es": "Marroquí"},
    "Algerian": {"fr": "Algérien", "it": "Algerino", "ar": "جزائري", "es": "Argelino"},
    "Tunisian": {"fr": "Tunisien", "it": "Tunisino", "ar": "تونسي", "es": "Tunecino"},
    "Oriental": {"fr": "Oriental", "it": "Orientale", "ar": "مشرقي", "es": "Oriental"},

    # ---------------------------------------------------------------------
    # M11.9 — identity + near-you + request-city.
    # ---------------------------------------------------------------------
    "Popular near %(city)s": {
        "fr": "Populaire près de %(city)s",
        "it": "Popolare vicino a %(city)s",
        "ar": "الأكثر رواجًا بالقرب من %(city)s",
        "es": "Popular cerca de %(city)s",
    },
    "Request %(city)s on Souk": {
        "fr": "Demander %(city)s sur Souk",
        "it": "Richiedi %(city)s su Souk",
        "ar": "طلب %(city)s على سوق",
        "es": "Solicitar %(city)s en Souk",
    },
    "email (optional)": {
        "fr": "email (facultatif)",
        "it": "email (facoltativo)",
        "ar": "البريد الإلكتروني (اختياري)",
        "es": "correo (opcional)",
    },
    "Notify me": {"fr": "Me notifier", "it": "Avvisami", "ar": "أشعرني", "es": "Avísame"},
    "Thanks — we've flagged %(city)s for an upcoming launch.": {
        "fr": "Merci — nous avons noté %(city)s pour un lancement à venir.",
        "it": "Grazie — abbiamo segnato %(city)s per un lancio futuro.",
        "ar": "شكرًا — أضفنا %(city)s لإطلاق قادم.",
        "es": "Gracias — hemos anotado %(city)s para un lanzamiento futuro.",
    },

    # ---------------------------------------------------------------------
    # M12 — launch-correction: forms, approval panel, email templates.
    # ---------------------------------------------------------------------
    "Start typing a city name. Belgium, France and Italy are supported — customers filter listings by these areas.": {
        "fr": "Commencez à taper le nom d'une ville. La Belgique, la France et l'Italie sont prises en charge — les clients filtrent les annonces par zone.",
        "it": "Inizia a digitare il nome di una città. Belgio, Francia e Italia sono supportati — i clienti filtrano gli annunci per zona.",
        "ar": "ابدأ بكتابة اسم مدينة. بلجيكا وفرنسا وإيطاليا مدعومة — يصفّي العملاء الإعلانات حسب المنطقة.",
        "es": "Empieza a escribir el nombre de una ciudad. Bélgica, Francia e Italia están soportados — los clientes filtran anuncios por zona.",
    },
    "Type a city name…": {"fr": "Tapez le nom d'une ville…", "it": "Digita il nome di una città…", "ar": "اكتب اسم مدينة…", "es": "Escribe el nombre de una ciudad…"},
    "Review by": {"fr": "Examen par", "it": "Esame a cura di", "ar": "المراجعة من قِبل", "es": "Revisión por"},
    "Souk team": {"fr": "L'équipe Souk", "it": "Il team di Souk", "ar": "فريق سوق", "es": "El equipo de Souk"},
    "Turnaround": {"fr": "Délai", "it": "Tempo di risposta", "ar": "المدة", "es": "Tiempo de respuesta"},
    "1–2 business days": {"fr": "1 à 2 jours ouvrables", "it": "1-2 giorni lavorativi", "ar": "يوم إلى يومين عمل", "es": "1 a 2 días laborables"},
    "Before your listings go public": {
        "fr": "Avant que vos annonces soient publiques",
        "it": "Prima che i tuoi annunci siano pubblici",
        "ar": "قبل أن تصبح إعلاناتك عامة",
        "es": "Antes de que tus anuncios sean públicos",
    },
    "You're approved — your storefront is live.": {
        "fr": "Vous êtes approuvé — votre boutique est en ligne.",
        "it": "Sei approvato — la tua vetrina è online.",
        "ar": "تمت الموافقة عليك — متجرك نشط.",
        "es": "Estás aprobado — tu tienda está en línea.",
    },
    "Listings you publish go public immediately. Drafts stay private until you publish them.": {
        "fr": "Les annonces que vous publiez deviennent immédiatement visibles. Les brouillons restent privés jusqu'à leur publication.",
        "it": "Gli annunci che pubblichi diventano subito pubblici. Le bozze restano private finché non le pubblichi.",
        "ar": "الإعلانات التي تنشرها تصبح عامة فورًا. تبقى المسودات خاصة حتى تنشرها.",
        "es": "Los anuncios que publicas se hacen públicos de inmediato. Los borradores permanecen privados hasta que los publiques.",
    },
    "Your storefront is paused.": {
        "fr": "Votre boutique est en pause.",
        "it": "La tua vetrina è in pausa.",
        "ar": "متجرك متوقف مؤقتًا.",
        "es": "Tu tienda está en pausa.",
    },
    "A Souk team member will be in touch. New listings will not appear publicly until you're restored.": {
        "fr": "Un membre de l'équipe Souk vous contactera. Les nouvelles annonces ne seront pas visibles tant que votre compte n'est pas rétabli.",
        "it": "Un membro del team Souk ti contatterà. I nuovi annunci non saranno visibili finché il tuo account non viene ripristinato.",
        "ar": "سيتواصل معك أحد أعضاء فريق سوق. لن تظهر الإعلانات الجديدة علنًا حتى يُعاد تنشيطك.",
        "es": "Un miembro del equipo Souk se pondrá en contacto. Los nuevos anuncios no aparecerán públicamente hasta que tu cuenta sea restaurada.",
    },
    "Your storefront is under review.": {
        "fr": "Votre boutique est en cours de validation.",
        "it": "La tua vetrina è in fase di revisione.",
        "ar": "متجرك قيد المراجعة.",
        "es": "Tu tienda está en revisión.",
    },
    "Our team manually reviews every new provider within 1–2 business days. You'll receive an email as soon as you're approved, and your published listings will go live automatically.": {
        "fr": "Notre équipe examine manuellement chaque nouveau prestataire sous 1 à 2 jours ouvrables. Vous recevrez un email dès validation, et vos annonces publiées passeront automatiquement en ligne.",
        "it": "Il nostro team rivede manualmente ogni nuovo fornitore entro 1–2 giorni lavorativi. Riceverai un'email non appena approvato, e i tuoi annunci pubblicati andranno online automaticamente.",
        "ar": "يراجع فريقنا يدويًا كل مزود جديد خلال يوم إلى يومين عمل. ستتلقى رسالة بريد إلكتروني فور الموافقة، وستُنشر إعلاناتك تلقائيًا.",
        "es": "Nuestro equipo revisa manualmente a cada nuevo proveedor en 1–2 días laborables. Recibirás un correo cuando seas aprobado y tus anuncios publicados se publicarán automáticamente.",
    },
    "Business name and bio": {
        "fr": "Nom de l'entreprise et bio",
        "it": "Nome azienda e biografia",
        "ar": "اسم العمل والسيرة",
        "es": "Nombre del negocio y biografía",
    },
    "At least one event or category": {
        "fr": "Au moins un événement ou une catégorie",
        "it": "Almeno un evento o una categoria",
        "ar": "مناسبة أو فئة واحدة على الأقل",
        "es": "Al menos un evento o categoría",
    },
    "At least one service area": {
        "fr": "Au moins une zone de service",
        "it": "Almeno una zona di servizio",
        "ar": "منطقة خدمة واحدة على الأقل",
        "es": "Al menos una zona de servicio",
    },
    "Public email and phone": {
        "fr": "Email et téléphone publics",
        "it": "Email e telefono pubblici",
        "ar": "البريد الإلكتروني والهاتف العامّان",
        "es": "Correo y teléfono públicos",
    },
    "At least one published listing": {
        "fr": "Au moins une annonce publiée",
        "it": "Almeno un annuncio pubblicato",
        "ar": "إعلان منشور واحد على الأقل",
        "es": "Al menos un anuncio publicado",
    },
    # Email templates
    "A note from Souk": {"fr": "Un mot de Souk", "it": "Un messaggio da Souk", "ar": "رسالة من سوق", "es": "Un mensaje de Souk"},
    "Email confirmation": {"fr": "Confirmation de l'email", "it": "Conferma email", "ar": "تأكيد البريد الإلكتروني", "es": "Confirmación de correo"},
    "Confirm your email address": {"fr": "Confirmez votre adresse email", "it": "Conferma il tuo indirizzo email", "ar": "أكّد عنوان بريدك الإلكتروني", "es": "Confirma tu dirección de correo"},
    "Confirm your email — Souk": {"fr": "Confirmez votre email — Souk", "it": "Conferma la tua email — Souk", "ar": "أكّد بريدك الإلكتروني — سوق", "es": "Confirma tu correo — Souk"},
    "Welcome to Souk, %(user_display)s.": {
        "fr": "Bienvenue sur Souk, %(user_display)s.",
        "it": "Benvenuto su Souk, %(user_display)s.",
        "ar": "مرحبًا بك في سوق، %(user_display)s.",
        "es": "Bienvenido a Souk, %(user_display)s.",
    },
    "Please confirm this email address is yours — we use it to notify you about approvals, inquiries, and quote responses.": {
        "fr": "Merci de confirmer que cette adresse vous appartient — nous l'utilisons pour vos notifications d'approbation, de contact et de devis.",
        "it": "Conferma che questa è la tua email — la usiamo per notificarti approvazioni, richieste e risposte ai preventivi.",
        "ar": "يرجى تأكيد أن هذا البريد الإلكتروني ملكك — نستخدمه لإشعارات الموافقة والاستفسارات والعروض.",
        "es": "Confirma que esta dirección es tuya — la usamos para avisarte de aprobaciones, consultas y respuestas de presupuesto.",
    },
    "Your verification code is:": {
        "fr": "Votre code de vérification :",
        "it": "Il tuo codice di verifica:",
        "ar": "رمز التحقق الخاص بك:",
        "es": "Tu código de verificación:",
    },
    "Confirm my email": {"fr": "Confirmer mon email", "it": "Conferma la mia email", "ar": "تأكيد بريدي الإلكتروني", "es": "Confirmar mi correo"},
    "If the button doesn't work, copy and paste this link into your browser:": {
        "fr": "Si le bouton ne fonctionne pas, copiez-collez ce lien dans votre navigateur :",
        "it": "Se il pulsante non funziona, copia e incolla questo link nel tuo browser:",
        "ar": "إذا لم يعمل الزر، انسخ هذا الرابط والصقه في المتصفح:",
        "es": "Si el botón no funciona, copia y pega este enlace en tu navegador:",
    },
    "You received this because someone gave your email when creating an account on Souk. If that wasn't you, ignore this email — nothing will happen.": {
        "fr": "Vous recevez ce message parce que quelqu'un a saisi cette adresse pour créer un compte Souk. Si ce n'était pas vous, ignorez simplement cet email — rien ne se passera.",
        "it": "Ricevi questa email perché qualcuno ha inserito il tuo indirizzo creando un account Souk. Se non eri tu, ignora questa email — non accadrà nulla.",
        "ar": "تلقّيت هذه الرسالة لأن أحدهم استخدم بريدك لإنشاء حساب على سوق. إذا لم تكن أنت، تجاهل الرسالة — لن يحدث شيء.",
        "es": "Recibes este correo porque alguien usó tu dirección al crear una cuenta en Souk. Si no fuiste tú, ignóralo — no pasará nada.",
    },
    "Souk — the event-first local marketplace for the Muslim & Arab community.": {
        "fr": "Souk — la place de marché locale pour les événements de la communauté musulmane et arabe.",
        "it": "Souk — il mercato locale per eventi della comunità musulmana e araba.",
        "ar": "سوق — المتجر المحلي الذي يركّز على المناسبات في المجتمع المسلم والعربي.",
        "es": "Souk — el mercado local enfocado en los eventos de la comunidad musulmana y árabe.",
    },
    "You received this email because you have an account on Souk.": {
        "fr": "Vous recevez cet email parce que vous avez un compte sur Souk.",
        "it": "Ricevi questa email perché hai un account su Souk.",
        "ar": "تلقّيت هذه الرسالة لأن لديك حسابًا على سوق.",
        "es": "Recibes este correo porque tienes una cuenta en Souk.",
    },

    # ---------------------------------------------------------------------
    # M12.5 — listing city picker, branded provider/inquiry emails,
    # onboarding review clarity.
    # ---------------------------------------------------------------------
    "Cities this listing serves": {
        "fr": "Villes que cette annonce dessert",
        "it": "Città coperte da questo annuncio",
        "ar": "المدن التي يغطيها هذا الإعلان",
        "es": "Ciudades cubiertas por este anuncio",
    },
    "Optional. Leave blank to inherit your storefront's service areas. Set to narrow where THIS listing is offered (e.g. delivery only in Brussels).": {
        "fr": "Facultatif. Laissez vide pour hériter des zones de votre boutique. À remplir pour restreindre CETTE annonce (par ex. livraison uniquement à Bruxelles).",
        "it": "Opzionale. Lascia vuoto per ereditare le zone della tua vetrina. Compila per restringere QUESTO annuncio (es. consegna solo a Bruxelles).",
        "ar": "اختياري. اتركه فارغًا لاستخدام مناطق متجرك. املأه لتضييق نطاق هذا الإعلان تحديدًا.",
        "es": "Opcional. Déjalo en blanco para heredar las zonas de tu tienda. Rellénalo para limitar solo este anuncio.",
    },
    "Your Souk storefront is approved": {
        "fr": "Votre boutique Souk est approuvée",
        "it": "La tua vetrina Souk è approvata",
        "ar": "تمت الموافقة على متجرك على سوق",
        "es": "Tu tienda de Souk ha sido aprobada",
    },
    "Storefront approved": {"fr": "Boutique approuvée", "it": "Vetrina approvata", "ar": "متجر معتمد", "es": "Tienda aprobada"},
    "Your Souk storefront is paused": {
        "fr": "Votre boutique Souk est en pause",
        "it": "La tua vetrina Souk è in pausa",
        "ar": "متجرك على سوق متوقف مؤقتًا",
        "es": "Tu tienda de Souk está en pausa",
    },
    "Storefront paused": {"fr": "Boutique en pause", "it": "Vetrina in pausa", "ar": "متجر متوقف", "es": "Tienda en pausa"},
    "Welcome aboard, %(name)s.": {
        "fr": "Bienvenue à bord, %(name)s.",
        "it": "Benvenuto a bordo, %(name)s.",
        "ar": "أهلًا بك، %(name)s.",
        "es": "Bienvenido a bordo, %(name)s.",
    },
    "Our team has finished reviewing your storefront — it's live on Souk right now.": {
        "fr": "Notre équipe a fini d'examiner votre boutique — elle est en ligne dès maintenant sur Souk.",
        "it": "Il nostro team ha terminato la revisione della tua vetrina — è online su Souk proprio ora.",
        "ar": "أنهى فريقنا مراجعة متجرك — هو نشط الآن على سوق.",
        "es": "Nuestro equipo terminó la revisión de tu tienda — ya está en línea en Souk.",
    },
    "What changes for you": {"fr": "Ce qui change pour vous", "it": "Cosa cambia per te", "ar": "ما الذي يتغيّر لك", "es": "Qué cambia para ti"},
    "Listings you publish go public immediately.": {
        "fr": "Les annonces que vous publiez deviennent immédiatement visibles.",
        "it": "Gli annunci che pubblichi sono subito pubblici.",
        "ar": "الإعلانات التي تنشرها تصبح عامة فورًا.",
        "es": "Los anuncios que publicas se hacen públicos de inmediato.",
    },
    "Buyers can send inquiries and quote requests.": {
        "fr": "Les acheteurs peuvent envoyer des demandes de contact et de devis.",
        "it": "Gli acquirenti possono inviare richieste e preventivi.",
        "ar": "يمكن للمشترين إرسال الاستفسارات وطلبات عروض الأسعار.",
        "es": "Los compradores pueden enviar consultas y solicitudes de presupuesto.",
    },
    "Your storefront page, cover photo and universe tags are visible to everyone.": {
        "fr": "Votre page boutique, votre photo de couverture et vos univers sont visibles de tous.",
        "it": "La tua pagina vetrina, la foto di copertina e i tag universi sono visibili a tutti.",
        "ar": "صفحة متجرك وصورة الغلاف وعلامات العوالم مرئية للجميع.",
        "es": "Tu página de tienda, la foto de portada y las etiquetas de universo son visibles para todos.",
    },
    "View my public storefront": {
        "fr": "Voir ma boutique publique",
        "it": "Visualizza la mia vetrina pubblica",
        "ar": "عرض متجري العام",
        "es": "Ver mi tienda pública",
    },
    "Manage your listings and inquiries from the provider dashboard:": {
        "fr": "Gérez vos annonces et vos messages depuis le tableau de bord prestataire :",
        "it": "Gestisci annunci e richieste dal pannello fornitore:",
        "ar": "أدِر إعلاناتك واستفساراتك من لوحة تحكم المزود:",
        "es": "Gestiona anuncios y consultas desde el panel de proveedor:",
    },
    "Your provider storefront has been paused. It no longer appears on Souk, and your published listings are temporarily hidden.": {
        "fr": "Votre boutique est en pause. Elle n'apparaît plus sur Souk et vos annonces publiées sont temporairement masquées.",
        "it": "La tua vetrina è in pausa. Non appare più su Souk e i tuoi annunci pubblicati sono temporaneamente nascosti.",
        "ar": "تم تعليق متجرك. لم يعد يظهر على سوق، وإعلاناتك المنشورة مخفية مؤقتًا.",
        "es": "Tu tienda está en pausa. Ya no aparece en Souk y tus anuncios publicados están temporalmente ocultos.",
    },
    "This is reversible. A Souk team member will be in touch shortly — or you can reply to this email to reach us directly.": {
        "fr": "C'est réversible. Un membre de l'équipe Souk vous contactera sous peu — ou répondez directement à cet email pour nous joindre.",
        "it": "È reversibile. Un membro del team Souk ti contatterà a breve — o rispondi a questa email per raggiungerci direttamente.",
        "ar": "هذا قابل للرجوع. سيتواصل معك أحد أعضاء فريق سوق قريبًا — أو رُدّ على هذه الرسالة للوصول إلينا مباشرة.",
        "es": "Es reversible. Un miembro del equipo Souk se pondrá en contacto pronto — o responde a este correo para contactarnos directamente.",
    },
    "Open my dashboard": {"fr": "Ouvrir mon tableau de bord", "it": "Apri il mio pannello", "ar": "افتح لوحتي", "es": "Abrir mi panel"},
    "Your listings and data are safe. Nothing has been deleted.": {
        "fr": "Vos annonces et données sont en sécurité. Rien n'a été supprimé.",
        "it": "I tuoi annunci e dati sono al sicuro. Nulla è stato eliminato.",
        "ar": "إعلاناتك وبياناتك آمنة. لم يُحذف شيء.",
        "es": "Tus anuncios y datos están a salvo. No se ha borrado nada.",
    },
    "New inquiry": {"fr": "Nouvelle demande", "it": "Nuova richiesta", "ar": "استفسار جديد", "es": "Nueva consulta"},
    "Hi %(name)s,": {
        "fr": "Bonjour %(name)s,",
        "it": "Ciao %(name)s,",
        "ar": "مرحبًا %(name)s،",
        "es": "Hola %(name)s,",
    },
    "You have a new inquiry from <strong>%(email)s</strong> on:": {
        "fr": "Vous avez une nouvelle demande de <strong>%(email)s</strong> sur :",
        "it": "Hai una nuova richiesta da <strong>%(email)s</strong> su:",
        "ar": "لديك استفسار جديد من <strong>%(email)s</strong> على:",
        "es": "Tienes una nueva consulta de <strong>%(email)s</strong> sobre:",
    },
    "Their message": {"fr": "Leur message", "it": "Il loro messaggio", "ar": "رسالتهم", "es": "Su mensaje"},
    "Reply from my inbox": {"fr": "Répondre depuis ma boîte", "it": "Rispondi dalla posta", "ar": "الرد من صندوق الوارد", "es": "Responder desde mi bandeja"},
    "New quote request": {"fr": "Nouvelle demande de devis", "it": "Nuova richiesta di preventivo", "ar": "طلب عرض سعر جديد", "es": "Nueva solicitud de presupuesto"},
    "You have a new quote request from <strong>%(name)s</strong> on:": {
        "fr": "Vous avez une nouvelle demande de devis de <strong>%(name)s</strong> sur :",
        "it": "Hai una nuova richiesta di preventivo da <strong>%(name)s</strong> su:",
        "ar": "لديك طلب عرض سعر جديد من <strong>%(name)s</strong> على:",
        "es": "Tienes una nueva solicitud de presupuesto de <strong>%(name)s</strong> sobre:",
    },
    "Key facts": {"fr": "Faits clés", "it": "Informazioni chiave", "ar": "أبرز المعطيات", "es": "Datos clave"},
    "Open in my quote inbox": {
        "fr": "Ouvrir dans ma boîte de devis",
        "it": "Apri nella mia posta preventivi",
        "ar": "افتح في صندوق عروض الأسعار",
        "es": "Abrir en mi bandeja de presupuestos",
    },
    "Quote reply": {"fr": "Réponse au devis", "it": "Risposta al preventivo", "ar": "رد على العرض", "es": "Respuesta al presupuesto"},
    "<strong>%(name)s</strong> replied to your quote request on:": {
        "fr": "<strong>%(name)s</strong> a répondu à votre demande de devis sur :",
        "it": "<strong>%(name)s</strong> ha risposto alla tua richiesta di preventivo su:",
        "ar": "ردّ <strong>%(name)s</strong> على طلب عرض السعر على:",
        "es": "<strong>%(name)s</strong> respondió a tu solicitud de presupuesto sobre:",
    },
    "They plan to follow up by <strong>%(date)s</strong>.": {
        "fr": "Ils prévoient de revenir vers vous d'ici <strong>%(date)s</strong>.",
        "it": "Prevedono di ricontattarti entro <strong>%(date)s</strong>.",
        "ar": "يخطّطون للمتابعة بحلول <strong>%(date)s</strong>.",
        "es": "Planean volver a contactarte antes del <strong>%(date)s</strong>.",
    },
    "Open on Souk": {"fr": "Ouvrir sur Souk", "it": "Apri su Souk", "ar": "افتح على سوق", "es": "Abrir en Souk"},
    "Event": {"fr": "Événement", "it": "Evento", "ar": "المناسبة", "es": "Evento"},
    "Category": {"fr": "Catégorie", "it": "Categoria", "ar": "الفئة", "es": "Categoría"},
    "Date": {"fr": "Date", "it": "Data", "ar": "التاريخ", "es": "Fecha"},
    "Guests": {"fr": "Invités", "it": "Ospiti", "ar": "عدد الضيوف", "es": "Invitados"},
    "Budget": {"fr": "Budget", "it": "Budget", "ar": "الميزانية", "es": "Presupuesto"},
    "Preferred contact": {"fr": "Contact préféré", "it": "Contatto preferito", "ar": "طريقة التواصل المفضّلة", "es": "Contacto preferido"},
    "flexible": {"fr": "flexible", "it": "flessibile", "ar": "مرن", "es": "flexible"},
    # Onboarding review polish
    "Ready to submit": {"fr": "Prêt à soumettre", "it": "Pronto a inviare", "ar": "جاهز للإرسال", "es": "Listo para enviar"},
    "We'll review your profile and notify you once approved — usually within 1–2 business days. Meanwhile you can keep polishing your listing from the provider dashboard.": {
        "fr": "Nous examinerons votre profil et vous notifierons une fois approuvé — généralement sous 1 à 2 jours ouvrables. Entre-temps, vous pouvez continuer à peaufiner votre annonce depuis le tableau de bord prestataire.",
        "it": "Esamineremo il tuo profilo e ti informeremo una volta approvato — di solito entro 1–2 giorni lavorativi. Nel frattempo puoi continuare a perfezionare il tuo annuncio dal pannello fornitore.",
        "ar": "سنراجع ملفك الشخصي ونُعلمك بمجرد الموافقة — عادة خلال يوم إلى يومين عمل. في الأثناء يمكنك متابعة تحسين إعلانك من لوحة المزود.",
        "es": "Revisaremos tu perfil y te avisaremos cuando sea aprobado — normalmente en 1–2 días laborables. Mientras tanto puedes seguir puliendo tu anuncio desde el panel de proveedor.",
    },

    # ---------------------------------------------------------------------
    # M13 — full marketplace redesign: navbar mega-menu, new homepage hero,
    # category/event index restructure.
    # ---------------------------------------------------------------------
    "Browse": {"fr": "Parcourir", "it": "Sfoglia", "ar": "تصفح", "es": "Explorar"},
    "By event": {"fr": "Par événement", "it": "Per evento", "ar": "حسب المناسبة", "es": "Por evento"},
    "By category": {"fr": "Par catégorie", "it": "Per categoria", "ar": "حسب الفئة", "es": "Por categoría"},
    "All events": {"fr": "Tous les événements", "it": "Tutti gli eventi", "ar": "جميع المناسبات", "es": "Todos los eventos"},
    "All categories": {"fr": "Toutes les catégories", "it": "Tutte le categorie", "ar": "جميع الفئات", "es": "Todas las categorías"},
    "Browse events": {"fr": "Parcourir les événements", "it": "Sfoglia gli eventi", "ar": "تصفح المناسبات", "es": "Explorar eventos"},
    "Browse categories": {"fr": "Parcourir les catégories", "it": "Sfoglia le categorie", "ar": "تصفح الفئات", "es": "Explorar categorías"},
    "View all": {"fr": "Tout voir", "it": "Vedi tutto", "ar": "عرض الكل", "es": "Ver todo"},
    "Find what you need for your Islamic celebrations, near you.": {
        "fr": "Trouvez tout ce qu'il vous faut pour vos célébrations islamiques, près de chez vous.",
        "it": "Trova tutto ciò che serve per le tue celebrazioni islamiche, vicino a te.",
        "ar": "اعثر على كل ما تحتاجه لاحتفالاتك الإسلامية، بالقرب منك.",
        "es": "Encuentra todo lo que necesitas para tus celebraciones islámicas, cerca de ti.",
    },
    "Caterers, henna artists, modest fashion, sweets, gifts and prayer essentials — from trusted Moroccan, Algerian, Tunisian and Oriental providers across Belgium, France and Italy.": {
        "fr": "Traiteurs, artistes henné, mode pudique, pâtisseries, cadeaux et essentiels de prière — auprès de prestataires marocains, algériens, tunisiens et orientaux de confiance en Belgique, en France et en Italie.",
        "it": "Catering, artisti henné, moda modesta, dolci, regali ed essenziali per la preghiera — da fornitori marocchini, algerini, tunisini e orientali fidati in Belgio, Francia e Italia.",
        "ar": "تموين، فنانو حناء، أزياء محتشمة، حلويات، هدايا ومستلزمات الصلاة — من مزودين موثوقين مغاربة وجزائريين وتونسيين ومشرقيين عبر بلجيكا وفرنسا وإيطاليا.",
        "es": "Catering, artistas de henna, moda modesta, dulces, regalos y esenciales de oración — de proveedores marroquíes, argelinos, tunecinos y orientales de confianza en Bélgica, Francia e Italia.",
    },
    "What are you looking for?": {
        "fr": "Que cherchez-vous ?",
        "it": "Cosa stai cercando?",
        "ar": "عمّ تبحث؟",
        "es": "¿Qué estás buscando?",
    },
    "Search caterers, henna, sweets…": {
        "fr": "Traiteurs, henné, pâtisseries…",
        "it": "Catering, henné, dolci…",
        "ar": "تموين، حناء، حلويات…",
        "es": "Catering, henna, dulces…",
    },
    "Showing what's around <strong class=\"font-semibold text-sand-50\">%(city)s</strong>": {
        "fr": "On vous montre ce qu'il y a autour de <strong class=\"font-semibold text-sand-50\">%(city)s</strong>",
        "it": "Stiamo mostrando ciò che c'è intorno a <strong class=\"font-semibold text-sand-50\">%(city)s</strong>",
        "ar": "نعرض ما هو حول <strong class=\"font-semibold text-sand-50\">%(city)s</strong>",
        "es": "Te mostramos lo que hay alrededor de <strong class=\"font-semibold text-sand-50\">%(city)s</strong>",
    },
    "Browse all categories": {"fr": "Parcourir toutes les catégories", "it": "Sfoglia tutte le categorie", "ar": "تصفح جميع الفئات", "es": "Explorar todas las categorías"},
    "Browse all events": {"fr": "Parcourir tous les événements", "it": "Sfoglia tutti gli eventi", "ar": "تصفح جميع المناسبات", "es": "Explorar todos los eventos"},
}


def apply(locale_code: str) -> tuple[int, int]:
    """Apply the translations for one language. Returns (applied, total)."""
    po_path = LOCALE_DIR / locale_code / "LC_MESSAGES" / "django.po"
    if not po_path.exists():
        print(f"[skip] {locale_code}: {po_path} not found")
        return 0, 0
    po = polib.pofile(str(po_path))
    applied = 0
    unfuzzy = 0
    total = 0
    for entry in po:
        if entry.obsolete:
            continue
        total += 1
        tr = T.get(entry.msgid, {}).get(locale_code)
        if tr and not entry.msgstr:
            entry.msgstr = tr
            applied += 1
        # msgfmt silently skips fuzzy entries, so new msgids that
        # makemessages matched against a lookalike ship untranslated even
        # when the msgstr is correct. Strip the fuzzy flag once we have a
        # real msgstr so compilemessages honours it.
        if entry.msgstr and "fuzzy" in entry.flags:
            entry.flags = [f for f in entry.flags if f != "fuzzy"]
            entry.previous_msgid = None
            entry.previous_msgid_plural = None
            entry.previous_msgctxt = None
            unfuzzy += 1
    # Clear the fuzzy header flag so Django stops refusing to load the file.
    if po.metadata_is_fuzzy:
        po.metadata_is_fuzzy = []
    po.metadata["Language"] = locale_code
    po.metadata["PO-Revision-Date"] = "2026-04-14 11:00+0200"
    po.metadata["Content-Type"] = "text/plain; charset=UTF-8"
    po.save(str(po_path))
    return applied, total, unfuzzy


def main():
    for code in ("fr", "it", "ar", "es", "en"):
        applied, total, unfuzzy = apply(code)
        print(f"[{code}] applied {applied} / {total} entries, unfuzzed {unfuzzy}")


if __name__ == "__main__":
    main()
