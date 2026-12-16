from django import forms

from .models import Area, Section, Shelf


class AreaForm(forms.ModelForm):
    class Meta:
        model = Area
        fields = ('name',)


class SectionForm(forms.ModelForm):
    class Meta:
        model = Section
        fields = ('name', 'area')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['area'].queryset = Area.objects.order_by('name')


class ShelfForm(forms.ModelForm):
    class Meta:
        model = Shelf
        fields = ('name', 'section')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['section'].queryset = Section.objects.select_related(
            'area'
        ).order_by('area__name', 'name')
