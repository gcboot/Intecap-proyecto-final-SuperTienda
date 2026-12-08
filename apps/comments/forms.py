from crispy_forms.helper import FormHelper
from crispy_forms.layout import Div, Field, HTML, Layout, Submit
from django import forms

from .models import Comment


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["author_name", "rating", "content"]
        labels = {
            "author_name": "Tu nombre (opcional)",
            "rating": "¿Cómo calificas nuestro servicio?",
            "content": "Tu comentario",
        }
        help_texts = {
            "author_name": "Puedes dejarlo en blanco si prefieres comentar de forma anónima.",
            "rating": "Selecciona de 1 a 5 estrellas según tu experiencia.",
            "content": "Cuéntanos qué te gustó o en qué podemos mejorar.",
        }
        widgets = {
            "author_name": forms.TextInput(
                attrs={
                    "placeholder": "Ej. María López",
                    "autocomplete": "name",
                }
            ),
            "rating": forms.RadioSelect(),
            "content": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Escribe aquí tu comentario sobre el servicio...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["author_name"].required = False
        self.fields["rating"].required = True
        self.fields["rating"].choices = Comment.RatingChoices.choices
        self.fields["content"].required = True

        self.helper = FormHelper()
        self.helper.form_id = "comment-form"
        self.helper.form_method = "post"
        self.helper.label_class = "block mb-1.5 text-sm font-semibold text-slate-800"
        self.helper.layout = Layout(
            Field(
                "author_name",
                css_class="focus:border-amber-500 focus:ring-2 focus:ring-amber-400/40",
            ),
            Div(
                HTML(
                    """
                    <div id="star-rating-widget" class="mt-2 mb-1.5 hidden" role="radiogroup" aria-label="Calificación del servicio de 1 a 5 estrellas">
                        <div class="flex flex-wrap items-center gap-1.5">
                            <button type="button" data-star="1" aria-label="1 estrella - Muy malo" class="star-btn cursor-pointer rounded-md p-1 text-slate-300 transition hover:scale-110 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500">
                                <svg class="h-8 w-8" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
                            </button>
                            <button type="button" data-star="2" aria-label="2 estrellas - Regular" class="star-btn cursor-pointer rounded-md p-1 text-slate-300 transition hover:scale-110 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500">
                                <svg class="h-8 w-8" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
                            </button>
                            <button type="button" data-star="3" aria-label="3 estrellas - Bueno" class="star-btn cursor-pointer rounded-md p-1 text-slate-300 transition hover:scale-110 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500">
                                <svg class="h-8 w-8" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
                            </button>
                            <button type="button" data-star="4" aria-label="4 estrellas - Muy bueno" class="star-btn cursor-pointer rounded-md p-1 text-slate-300 transition hover:scale-110 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500">
                                <svg class="h-8 w-8" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
                            </button>
                            <button type="button" data-star="5" aria-label="5 estrellas - Excelente" class="star-btn cursor-pointer rounded-md p-1 text-slate-300 transition hover:scale-110 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500">
                                <svg class="h-8 w-8" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
                            </button>
                            <span id="star-rating-label" class="ml-2 text-sm font-medium text-amber-800"></span>
                        </div>
                    </div>
                    """
                ),
                Field("rating"),
                css_id="rating-field-wrapper",
            ),
            Field(
                "content",
                css_class="focus:border-amber-500 focus:ring-2 focus:ring-amber-400/40",
            ),
            Div(
                Submit(
                    "submit",
                    "Enviar comentario",
                    css_class="inline-flex w-full cursor-pointer items-center justify-center rounded-lg bg-amber-400 px-5 py-3 text-sm font-semibold text-slate-950 shadow-xs transition hover:bg-amber-500 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2 sm:w-auto",
                ),
                css_class="pt-2",
            ),
        )

    def clean_author_name(self) -> str:
        return (self.cleaned_data.get("author_name") or "").strip()

    def clean_content(self) -> str:
        content = (self.cleaned_data.get("content") or "").strip()
        if len(content) < 5:
            raise forms.ValidationError(
                "Por favor escribe un comentario de al menos 5 caracteres."
            )
        return content
