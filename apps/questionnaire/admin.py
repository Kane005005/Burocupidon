from django.contrib import admin

from .models import Chapter, Question, QuestionOption


class OptionInline(admin.TabularInline):
    model = QuestionOption
    extra = 0


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("title", "chapter", "question_type", "order", "is_active")
    list_filter = ("chapter", "question_type", "is_active")
    inlines = [OptionInline]


admin.site.register(Chapter)
