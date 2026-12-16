from django.db import migrations, models
class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [migrations.CreateModel(name='Inquiry',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('name',models.CharField(max_length=120)),('email',models.EmailField(max_length=254)),('service',models.CharField(choices=[('web','Web & software development'),('domains','Domains & hosting'),('support','IT support'),('other','Other inquiry')],max_length=30)),('message',models.TextField(max_length=2000)),('created_at',models.DateTimeField(auto_now_add=True)),('reviewed',models.BooleanField(default=False))],options={'ordering':['-created_at']})]
