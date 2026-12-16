from django.contrib import admin
from .models import Inquiry, WebsiteSettings
from .contact_mail import send_inquiry_email

@admin.register(WebsiteSettings)
class WebsiteSettingsAdmin(admin.ModelAdmin):
    readonly_fields = ('updated_at',)
    fieldsets = (
        ('Identity', {'fields': ('company_name', 'company_logo', 'favicon', 'tagline')}),
        ('Contact', {'fields': ('general_email', 'sales_email', 'phone_number', 'physical_address')}),
        ('Maintenance', {'fields': ('maintenance_mode_enabled', 'maintenance_response_mode', 'maintenance_heading', 'maintenance_description')}),
        ('Social media', {'fields': ('social_linkedin', 'social_facebook', 'social_instagram', 'social_github', 'social_x')}),
        ('SEO', {'fields': ('seo_title', 'seo_description', 'updated_at')}),
    )

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not WebsiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'email', 'subject', 'delivery_status', 'created_at', 'reviewed')
    list_filter = ('subject', 'delivery_status', 'reviewed')
    search_fields = ('name', 'email', 'message')
    readonly_fields = ('created_at', 'delivered_at', 'delivery_status')
    actions = ['retry_delivery']

    @admin.action(description='Retry email delivery for selected inquiries')
    def retry_delivery(self, request, queryset):
        sent = 0
        for inquiry in queryset.exclude(delivery_status=Inquiry.DeliveryStatus.SENT):
            if send_inquiry_email(inquiry):
                sent += 1
        self.message_user(request, f'{sent} inquiry email(s) delivered.')
