from django.contrib import admin

from .models import Answer, FinalDecision, ResponseSession

admin.site.register(ResponseSession)
admin.site.register(Answer)
admin.site.register(FinalDecision)
