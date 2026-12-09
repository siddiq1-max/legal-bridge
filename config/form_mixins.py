from django import forms


class BootstrapFormMixin:
    """Apply Bootstrap 5 classes consistently to all form widgets."""

    def _apply_bootstrap_classes(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css_class = 'form-check-input'
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css_class = 'form-select'
            elif isinstance(widget, forms.RadioSelect):
                continue
            else:
                css_class = 'form-control'

            existing = widget.attrs.get('class', '')
            if css_class not in existing:
                widget.attrs['class'] = f'{existing} {css_class}'.strip()
