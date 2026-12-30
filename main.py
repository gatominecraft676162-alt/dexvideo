import os, sys, threading
sys.stdout = sys.stderr = open(os.devnull, "w")
from pathlib import Path

import certifi
os.environ["SSL_CERT_FILE"] = certifi.where()

import yt_dlp
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import AsyncImage
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from jnius import autoclass, cast
from android.runnable import run_on_ui_thread


class DexVideo(App):
    def build(self):
        Window.clearcolor = (.06, .06, .06, 1)
        Window.bind(on_keyboard=self.voltar)
        self.pasta = Path(self.user_data_dir) / "dexdownload"
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.aba, self.player = "inicio", None

        raiz = BoxLayout(orientation="vertical")
        topo = BoxLayout(size_hint_y=None, height=dp(52), padding=dp(4), spacing=dp(4))
        topo.add_widget(Label(text="[b][color=ff0033]Dex[/color]Video[/b]",
                              markup=True, size_hint_x=.45))
        self.busca = TextInput(hint_text="Pesquisar", multiline=False,
            background_normal="", background_active="", padding=[dp(12), dp(12)],
            background_color=(.15, .15, .15, 1), foreground_color=(1, 1, 1, 1))
        self.busca.bind(on_text_validate=lambda *a: self.pesquisar())
        topo.add_widget(self.busca)
        raiz.add_widget(topo)

        self.status = Label(size_hint_y=None, height=dp(24))
        raiz.add_widget(self.status)
        self.meio = BoxLayout(orientation="vertical")
        raiz.add_widget(self.meio)

        abas = BoxLayout(size_hint_y=None, height=dp(56))
        for nome, aba in (("Início", "inicio"), ("Shorts", "shorts"), ("Biblioteca", "biblioteca")):
            abas.add_widget(Button(text=nome, background_normal="", background_color=(.13, .13, .13, 1),
                                   on_release=lambda b, a=aba: self.abrir(a)))
        raiz.add_widget(abas)
        self.resultados = []
        self.abrir("inicio")
        return raiz

    def abrir(self, aba):
        self.aba = aba
        self.fechar_player()
        self.meio.clear_widgets()
        lista = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12))
        lista.bind(minimum_height=lista.setter("height"))
        if aba == "biblioteca":
            for arq in sorted(self.pasta.glob("*.mp4")):
                lista.add_widget(self.botao(arq.stem, lambda a=arq: self.tocar(a)))
        else:
            for v in self.resultados:
                curto = 0 < (v.get("duration") or 0) <= 180
                if aba == "shorts" and not curto:
                    continue
                lista.add_widget(AsyncImage(
                    source=f"https://i.ytimg.com/vi/{v['id']}/mqdefault.jpg",
                    size_hint_y=None, height=Window.width * 9 / 16, fit_mode="contain"))
                lista.add_widget(self.botao(v["title"], lambda i=v["id"]: self.baixar(i)))
        if not lista.children:
            lista.add_widget(self.botao("Nada aqui ainda. Pesquise um vídeo.", self.busca_foco))
        rolagem = ScrollView()
        rolagem.add_widget(lista)
        self.meio.add_widget(rolagem)

    def busca_foco(self):
        self.busca.focus = True

    def botao(self, texto, acao):
        b = Button(text=texto, size_hint_y=None, height=dp(64), halign="left",
                   valign="middle", background_normal="", background_color=(.06, .06, .06, 1))
        b.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(16), s[1])),
               on_release=lambda w: acao())
        return b

    def avisar(self, texto):
        Clock.schedule_once(lambda dt: setattr(self.status, "text", texto))

    def em_segundo_plano(self, tarefa):
        def rodar():
            try:
                tarefa()
            except Exception as e:
                self.avisar(f"Erro: {str(e)[:60]}")
        threading.Thread(target=rodar, daemon=True).start()

    def pesquisar(self):
        termo = self.busca.text.strip()
        if not termo:
            return

        def tarefa():
            with yt_dlp.YoutubeDL({"extract_flat": True, "quiet": True}) as y:
                self.resultados = y.extract_info(f"ytsearch30:{termo}", download=False)["entries"]
            self.avisar("Toque num vídeo para baixar")
            Clock.schedule_once(lambda dt: self.abrir(
                "shorts" if self.aba == "shorts" else "inicio"))
        self.avisar("Pesquisando...")
        self.em_segundo_plano(tarefa)

    def baixar(self, ident):
        def tarefa():
            opcoes = {"format": "b[height<=360][ext=mp4]/b[ext=mp4]",
                      "outtmpl": str(self.pasta / "%(title).60B [%(id)s].%(ext)s"),
                      "quiet": True, "noprogress": True}
            with yt_dlp.YoutubeDL(opcoes) as y:
                y.download([f"https://youtu.be/{ident}"])
            self.avisar("Pronto! Veja na Biblioteca")
        self.avisar("Baixando...")
        self.em_segundo_plano(tarefa)

    def tocar(self, arq):
        self.player = True
        self.mostrar(str(arq))

    @run_on_ui_thread
    def mostrar(self, caminho):
        tela = autoclass("org.kivy.android.PythonActivity").mActivity
        v = autoclass("android.widget.VideoView")(tela)
        barra = autoclass("android.widget.MediaController")(tela)
        v.setZOrderOnTop(True)
        v.setFocusable(False)
        barra.setAnchorView(v)
        v.setMediaController(barra)
        v.setVideoPath(caminho)
        Medida = autoclass("android.widget.FrameLayout$LayoutParams")
        tela.addContentView(v, Medida(-1, -2, 17))
        v.start()
        self.video = v

    def fechar_player(self):
        if self.player:
            self.player = None
            self.esconder()

    @run_on_ui_thread
    def esconder(self):
        self.video.stopPlayback()
        cast("android.view.ViewGroup", self.video.getParent()).removeView(self.video)

    def voltar(self, janela, tecla, *a):
        if tecla == 27 and self.player:
            self.abrir(self.aba)
            return True
        return False


DexVideo().run()
