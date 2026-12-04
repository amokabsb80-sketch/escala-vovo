# src/escala_vovo/app.py
"""Aplicação principal - Escala da Vovó"""

import streamlit as st
from datetime import date, time
import uuid

# Imports do projeto
from escala_vovo.core.models import Cuidador, Turno
from escala_vovo.core.rules import RegrasEscala
from escala_vovo.services.calendar_service import CalendarService
from escala_vovo.infrastructure.supabase_repository import SupabaseRepository
from escala_vovo.config.auth import (
    verificar_senha_admin, is_admin_autenticado,
    fazer_login_admin, fazer_logout_admin
)

# ============================================
# CONFIGURAÇÃO DA PÁGINA
# ============================================
st.set_page_config(
    page_title="Escala da Vovó",
    page_icon="👵",
    layout="wide",
)


# ============================================
# INICIALIZAÇÃO
# ============================================
@st.cache_resource
def get_repository():
    return SupabaseRepository()


repo = get_repository()


# ============================================
# FUNÇÕES COM CACHE (OTIMIZAÇÃO)
# ============================================
@st.cache_data(ttl=30)
def get_turnos_mes(ano: int, mes: int):
    """Busca todos os turnos do mês de uma vez"""
    return repo.listar_turnos_do_mes(ano, mes)


@st.cache_data(ttl=60)
def get_cuidadores_dict():
    """Busca todos os cuidadores e retorna como dict {id: cuidador}"""
    cuidadores = repo.listar_cuidadores()
    return {c['id']: c for c in cuidadores}


@st.cache_data(ttl=60)
def get_cuidadores_ativos():
    """Busca apenas cuidadores ativos"""
    return repo.listar_cuidadores_ativos()


def limpar_cache():
    """Limpa todos os caches após mudanças"""
    st.cache_data.clear()


# ============================================
# CSS PERSONALIZADO
# ============================================
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #f5f7fa, #e4e8eb);
    }

    .header-title {
        text-align: center;
        color: #2c3e50;
        font-size: 3em;
        font-weight: bold;
        margin-bottom: 0;
    }

    .header-subtitle {
        text-align: center;
        color: #7f8c8d;
        font-size: 1.2em;
        margin-top: 0;
    }

    .cuidador-card {
        background: white;
        border-radius: 12px;
        padding: 15px;
        margin: 8px 0;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        border-left: 5px solid;
    }

    .calendario-header {
        text-align: center;
        font-weight: bold;
        color: #2c3e50;
        padding: 8px 0;
        background: #ecf0f1;
        border-radius: 6px;
        font-size: 0.9em;
    }
    /* ============================================
       DIA ATUAL - DESTAQUE COM ANIMAÇÃO
       ============================================ */
    @keyframes pulse-dia-hoje {
        0%, 100% {
            outline-color: #00E5FF;
            box-shadow: 0 0 0 0 rgba(0, 229, 255, 0.7),
                        0 0 20px 4px rgba(0, 229, 255, 0.4);
        }
        50% {
            outline-color: #7FFF00;
            box-shadow: 0 0 0 6px rgba(127, 255, 0, 0.3),
                        0 0 30px 8px rgba(127, 255, 0, 0.5);
        }
    }
    
    .dia-hoje {
        outline: 4px solid #00E5FF !important;
        outline-offset: 3px !important;
        animation: pulse-dia-hoje 2s ease-in-out infinite !important;
        transform: scale(1.03);
        position: relative;
        z-index: 10;
    }
    
    .dia-hoje .badge-hoje {
        position: absolute;
        top: -10px;
        right: -8px;
        background: linear-gradient(135deg, #00E5FF, #7FFF00);
        color: #000;
        font-size: 0.65em;
        font-weight: bold;
        padding: 3px 8px;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        z-index: 11;
        animation: pulse-badge 2s ease-in-out infinite;
    }
    
    @keyframes pulse-badge {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.1); }
    }
</style>
""", unsafe_allow_html=True)

# ============================================
# CABEÇALHO
# ============================================
st.markdown('<h1 class="header-title">👵 Escala da Vovó</h1>', unsafe_allow_html=True)
st.markdown('<p class="header-subtitle">Gerenciamento de cuidadores</p>', unsafe_allow_html=True)
st.markdown("---")

# ============================================
# SIDEBAR - CONTROLE DE ACESSO
# ============================================
with st.sidebar:
    st.markdown("## 🔐 Acesso")

    if is_admin_autenticado():
        is_admin = True
        st.success("🔓 Modo Administrador")

        if st.button("🚪 Sair do modo admin"):
            fazer_logout_admin()
            st.rerun()
    else:
        is_admin = False

        with st.expander("🔒 Entrar como administrador"):
            with st.form("form_admin_login"):
                senha = st.text_input(
                    "Senha de administrador",
                    type="password",
                    placeholder="Digite a senha..."
                )
                entrar = st.form_submit_button("Entrar")

                if entrar:
                    if verificar_senha_admin(senha):
                        fazer_login_admin()
                        st.success("✅ Bem-vindo, administrador!")
                        st.rerun()
                    else:
                        st.error("❌ Senha incorreta")

    st.markdown("---")

    st.markdown("## 📅 Filtro")
    anos = CalendarService.get_anos_disponiveis()

    # Define o ano atual (ou o mais próximo disponível)
    hoje = date.today()
    ano_atual = hoje.year

    if ano_atual in anos:
        index_ano = anos.index(ano_atual)
    else:
        index_ano = 0

    ano = st.selectbox("Ano", anos, index=index_ano)

    meses = CalendarService.get_meses(ano)
    nomes_meses = [m[1] for m in meses]
    meses_numeros = [m[0] for m in meses]

    # Define o mês atual (se o ano for o atual e o mês está disponível)
    if ano == ano_atual and hoje.month in meses_numeros:
        index_mes = meses_numeros.index(hoje.month)
    else:
        index_mes = 0

    mes_nome = st.selectbox("Mês", nomes_meses, index=index_mes)
    mes = [m[0] for m in meses if m[1] == mes_nome][0]

    st.markdown("---")

    st.markdown("## 📊 Estatísticas")
    stats = repo.estatisticas()
    st.metric("Cuidadores", stats["total_cuidadores"])
    st.metric("Turnos", stats["total_turnos"])


# ============================================
# FUNÇÃO: CALENDÁRIO POR PERÍODO (CONSOLIDADO)
# ============================================
def render_calendario_periodo():
    # ============================================
    # DEFINIÇÕES (ANTES DE QUALQUER USO)
    # ============================================
    # weekday() retorna: 0=segunda, 1=terça, ..., 6=domingo
    DIAS_NOMES = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    DIAS_CURTOS_HEADER = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]

    st.markdown("### 📊 Relatório Calendário por Período")

    col1, col2 = st.columns(2)
    with col1:
        data_inicio = st.date_input(
            "Data inicial",
            value=date(2026, 11, 1),
            min_value=date(2026, 11, 1),
            max_value=date(2027, 12, 31),
            key="cal_periodo_inicio"
        )
    with col2:
        data_fim = st.date_input(
            "Data final",
            value=date(2026, 12, 31),
            min_value=date(2026, 11, 1),
            max_value=date(2027, 12, 31),
            key="cal_periodo_fim"
        )

    if data_inicio > data_fim:
        st.error("⚠️ Data de início deve ser anterior à data de fim!")
        return

    # Usa listar_turnos() e filtra em memória
    todos_turnos = repo.listar_turnos()

    turnos_periodo = []
    for t in todos_turnos:
        try:
            data_turno = date.fromisoformat(t["data"])
            if data_inicio <= data_turno <= data_fim:
                turnos_periodo.append(t)
        except (ValueError, KeyError):
            continue

    cuidadores_dict = get_cuidadores_dict()

    if not turnos_periodo:
        st.info(f"Nenhum turno no período de {data_inicio.strftime('%d/%m/%Y')} a {data_fim.strftime('%d/%m/%Y')}.")
        return

    # Agrupa por data
    turnos_por_data = {}
    for t in turnos_periodo:
        data_str = t["data"]
        if data_str not in turnos_por_data:
            turnos_por_data[data_str] = []
        cuidador = cuidadores_dict.get(t["cuidador_id"])
        if cuidador:
            turnos_por_data[data_str].append(cuidador)

    st.markdown("---")

    # Cabeçalho (domingo primeiro)
    header_cols = st.columns(7)
    for i, dia_semana in enumerate(DIAS_CURTOS_HEADER):
        with header_cols[i]:
            st.markdown(
                f"<div style='text-align:center; font-weight:bold; "
                f"background:#ecf0f1; padding:8px; border-radius:6px; "
                f"color:#2c3e50;'>{dia_semana}</div>",
                unsafe_allow_html=True
            )

    # ============================================
    # CALENDÁRIO CONSOLIDADO (domingo primeiro)
    # ============================================
    def offset_ate_domingo(d):
        return (d.weekday() + 1) % 7

    offset_inicio = offset_ate_domingo(data_inicio)
    primeiro_domingo = date.fromordinal(data_inicio.toordinal() - offset_inicio)

    total_dias = (data_fim - primeiro_domingo).days + 1
    total_semanas = (total_dias + 6) // 7

    dia_corrente = primeiro_domingo

    for _ in range(total_semanas):
        cols = st.columns(7)
        for i in range(7):
            with cols[i]:
                if dia_corrente < data_inicio or dia_corrente > data_fim:
                    st.markdown(
                        f"<div style='background:#f0f0f0; border-radius:8px; "
                        f"padding:8px; min-height:110px; opacity:0.3;'>"
                        f"<div style='font-weight:bold; color:#999; font-family:monospace;'>"
                        f"{dia_corrente.strftime('%d/%m/%y')}</div>"
                        f"<div style='font-size:0.7em; color:#999;'>"
                        f"{DIAS_NOMES[dia_corrente.weekday()]}</div>"
                        f"</div>",
                        unsafe_allow_html=True
                    )
                else:
                    data_iso = dia_corrente.isoformat()
                    cuidadores_dia = turnos_por_data.get(data_iso, [])
                    is_fim_semana = dia_corrente.weekday() >= 5

                    bg = "#fff5f5" if is_fim_semana else "#ffffff"
                    border = "#e74c3c" if is_fim_semana else "#bdc3c7"

                    # Verifica se é o dia de hoje
                    is_hoje = (dia_corrente == date.today())

                    classe_hoje = "dia-hoje" if is_hoje else ""
                    badge_hoje = '<div class="badge-hoje">HOJE</div>' if is_hoje else ""

                    card_html = (
                        f'<div class="{classe_hoje}" '
                        f'style="background:{bg}; border-left:4px solid {border}; '
                        f'border-radius:8px; padding:8px; margin:4px 0; min-height:110px;">'
                        #f'{badge_hoje}'
                        f'<div style="font-weight:bold; font-size:0.95em; color:#2c3e50; '
                        f'font-family:monospace; margin-bottom:2px;">'
                        f'{dia_corrente.strftime("%d/%m/%y")}</div>'
                        f'<div style="font-size:0.7em; color:#7f8c8d; '
                        f'margin-bottom:6px;">{DIAS_NOMES[dia_corrente.weekday()]}</div>'
                    )

                    for c in cuidadores_dia:
                        card_html += (
                            f'<div style="background:{c.get("cor", "#3498db")}; '
                            f'color:white; border-radius:4px; padding:4px 6px; '
                            f'margin:2px 0; font-size:0.85em; font-weight:500; '
                            f'white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">'
                            f'{c["nome"]}</div>'
                        )

                    card_html += '</div>'
                    st.markdown(card_html, unsafe_allow_html=True)

                dia_corrente = date.fromordinal(dia_corrente.toordinal() + 1)

    # Legenda
    st.markdown("---")
    st.markdown(
        "<div style='display:flex; gap:20px; justify-content:center; "
        "font-size:0.85em; color:#555;'>"
        "<div><span style='display:inline-block; width:14px; height:14px; "
        "background:#fff5f5; border:1px solid #e74c3c; border-radius:3px; "
        "vertical-align:middle; margin-right:6px;'></span>Fim de semana</div>"
        "<div><span style='display:inline-block; width:14px; height:14px; "
        "background:#f0f0f0; border-radius:3px; "
        "vertical-align:middle; margin-right:6px;'></span>Fora do período</div>"
        "</div>",
        unsafe_allow_html=True
    )

# ============================================
# TABS PRINCIPAIS
# ============================================
if is_admin:
    tab1, tab_rel, tab2, tab3 = st.tabs([
        "📅 Calendário",
        "📊 Relatório Calendário",
        "👥 Cuidadores",
        "⚙️ Configurações",
    ])
else:
    tab1, tab_rel = st.tabs(["📅 Calendário", "📊 Relatório Calendário"])
    tab2 = tab3 = None

# ============================================
# TAB 1: CALENDÁRIO
# ============================================
with tab1:
    st.markdown(f"### 📅 {mes_nome} de {ano}")

    estrutura = CalendarService.get_estrutura_mes(ano, mes)

    # OTIMIZAÇÃO: busca tudo de uma vez e monta dicionários
    turnos_mes = get_turnos_mes(ano, mes)
    cuidadores_dict = get_cuidadores_dict()

    # Agrupa turnos por data para acesso O(1)
    turnos_por_data = {}
    for t in turnos_mes:
        data_str = t['data']
        if data_str not in turnos_por_data:
            turnos_por_data[data_str] = []
        turnos_por_data[data_str].append(t)

    primeiro_dia = estrutura[0]['data']
    offset = primeiro_dia.weekday()

    # Cabeçalho
    dias_semana = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
    header_cols = st.columns(7)
    for i, dia in enumerate(dias_semana):
        with header_cols[i]:
            st.markdown(
                f"<div style='text-align:center; font-weight:bold; "
                f"background:#ecf0f1; padding:8px; border-radius:6px; "
                f"color:#2c3e50;'>{dia}</div>",
                unsafe_allow_html=True
            )

    # Monta grid
    todas_celulas = [None] * offset + estrutura
    while len(todas_celulas) % 7 != 0:
        todas_celulas.append(None)

    semanas = [todas_celulas[i:i+7] for i in range(0, len(todas_celulas), 7)]

    # Cuidadores ativos (para o selectbox)
    cuidadores_ativos = get_cuidadores_ativos()

    for semana in semanas:
        cols = st.columns(7)

        for i, dia_info in enumerate(semana):
            with cols[i]:
                if dia_info is None:
                    st.markdown(
                        "<div style='min-height:120px;'></div>",
                        unsafe_allow_html=True
                    )
                    continue

                # OTIMIZAÇÃO: acesso O(1) ao invés de consulta ao banco
                turnos_dia = turnos_por_data.get(dia_info['data'].isoformat(), [])

                bg = "#fff5f5" if dia_info['is_fim_semana'] else "#f8fbff"
                border = "#e74c3c" if dia_info['is_fim_semana'] else "#3498db"

                # Verifica se é o dia de hoje
                is_hoje = (dia_info['data'] == date.today())

                classe_hoje = "dia-hoje" if is_hoje else ""
                badge_hoje = '<div class="badge-hoje">HOJE</div>' if is_hoje else ""

                card_html = (
                    f'<div class="{classe_hoje}" '
                    f'style="background:{bg};border-left:4px solid {border};'
                    f'border-radius:8px;padding:8px;margin:4px 0;min-height:100px;">'
                    f'{badge_hoje}'
                    f'<div style="font-weight:bold;font-size:1.1em;color:#2c3e50;">'
                    f'{dia_info["dia"]}</div>'
                    f'<div style="color:#7f8c8d;font-size:0.75em;margin-bottom:5px;">'
                    f'{dia_info["dia_semana_curto"]}</div>'
                )

                for t in turnos_dia:
                    # OTIMIZAÇÃO: acesso O(1) ao invés de consulta
                    cuidador = cuidadores_dict.get(t['cuidador_id'])
                    if cuidador:
                        card_html += (
                            f'<div style="background:{cuidador["cor"]};color:white;'
                            f'border-radius:5px;padding:4px 6px;margin:2px 0;'
                            f'font-size:0.85em;font-weight:500;">{cuidador["nome"]}</div>'
                        )

                card_html += '</div>'
                st.markdown(card_html, unsafe_allow_html=True)

                # Botões (admin)
                if is_admin:
                    col_add, col_rm = st.columns(2)

                    with col_add:
                        with st.popover("➕"):
                            st.markdown(f"**{dia_info['data_formatada']}**")
                            if cuidadores_ativos:
                                nomes = [c['nome'] for c in cuidadores_ativos]
                                cuidador_nome = st.selectbox(
                                    "Cuidador", nomes,
                                    key=f"add_{dia_info['data']}"
                                )
                                cuidador_id = [
                                    c['id'] for c in cuidadores_ativos
                                    if c['nome'] == cuidador_nome
                                ][0]

                                if st.button("Confirmar",
                                           key=f"btn_{dia_info['data']}"):
                                    turnos_model = repo.to_turnos_model()
                                    cuidador_dict = cuidadores_dict.get(cuidador_id)
                                    pode, motivo = RegrasEscala.pode_alocar(
                                        cuidador_id, dia_info['data'],
                                        turnos_model, cuidador_dict
                                    )
                                    if pode:
                                        turno = Turno(
                                            id=str(uuid.uuid4())[:8],
                                            data=dia_info['data'],
                                            cuidador_id=cuidador_id,
                                        )
                                        repo.adicionar_turno(turno)
                                        limpar_cache()
                                        st.success("✅ Adicionado!")
                                        st.rerun()
                                    else:
                                        st.error(f"❌ {motivo}")
                            else:
                                st.warning("Cadastre cuidadores primeiro!")

                    with col_rm:
                        if turnos_dia:
                            with st.popover("🗑️"):
                                st.markdown(f"**Remover de {dia_info['data_formatada']}**")
                                for t in turnos_dia:
                                    cuidador = cuidadores_dict.get(t['cuidador_id'])
                                    if cuidador:
                                        if st.button(
                                            f"❌ {cuidador['nome']}",
                                            key=f"rm_{t['id']}"
                                        ):
                                            repo.remover_turno(t['id'])
                                            limpar_cache()
                                            st.rerun()

# ============================================
# TAB: RELATÓRIO CALENDÁRIO POR PERÍODO
# ============================================
with tab_rel:
    render_calendario_periodo()

# ============================================
# TAB 2: CUIDADORES (apenas admin)
# ============================================
if tab2 is not None:
    with tab2:
        st.markdown("### 👥 Gerenciar Cuidadores")

        # Inicializa estado de edição
        if "editando_cuidador" not in st.session_state:
            st.session_state["editando_cuidador"] = None

        todos_cuidadores = get_cuidadores_dict().values()

        if todos_cuidadores:
            todos_lista = list(todos_cuidadores)

            filtro = st.radio(
                "Mostrar",
                ["Todos", "Ativos", "Inativos"],
                horizontal=True,
                key="filtro_cuidadores"
            )

            if filtro == "Ativos":
                cuidadores_filtrados = [c for c in todos_lista if c['ativo']]
            elif filtro == "Inativos":
                cuidadores_filtrados = [c for c in todos_lista if not c['ativo']]
            else:
                cuidadores_filtrados = todos_lista

            st.markdown("---")

            if not cuidadores_filtrados:
                st.info(f"Nenhum cuidador {filtro.lower()} encontrado.")
            else:
                for c in cuidadores_filtrados:
                    # ============================================
                    # MODO EDIÇÃO
                    # ============================================
                    if st.session_state["editando_cuidador"] == c['id']:
                        st.markdown(f"#### ✏️ Editando: {c['nome']}")
                        with st.form(f"form_edit_cuidador_{c['id']}"):
                            nome_e = st.text_input(
                                "Nome",
                                value=c['nome'],
                                key=f"edit_nome_{c['id']}"
                            )
                            telefone_e = st.text_input(
                                "Telefone (opcional)",
                                value=c.get('telefone') or '',
                                key=f"edit_tel_{c['id']}"
                            )
                            cor_e = st.color_picker(
                                "Cor",
                                c.get('cor', '#3498db'),
                                key=f"edit_cor_{c['id']}"
                            )

                            st.markdown("**Disponibilidade:**")
                            col_a, col_b = st.columns(2)
                            with col_a:
                                pode_sabado_e = st.checkbox(
                                    "Trabalha aos sábados",
                                    value=c.get('pode_sabado', True),
                                    key=f"edit_sab_{c['id']}"
                                )
                            with col_b:
                                pode_domingo_e = st.checkbox(
                                    "Trabalha aos domingos",
                                    value=c.get('pode_domingo', True),
                                    key=f"edit_dom_{c['id']}"
                                )

                            col_salvar, col_cancelar = st.columns(2)
                            with col_salvar:
                                if st.form_submit_button("💾 Salvar", use_container_width=True):
                                    if nome_e:
                                        repo.atualizar_cuidador(
                                            c['id'],
                                            nome=nome_e,
                                            telefone=telefone_e or None,
                                            cor=cor_e,
                                            pode_sabado=pode_sabado_e,
                                            pode_domingo=pode_domingo_e,
                                        )
                                        limpar_cache()
                                        st.session_state["editando_cuidador"] = None
                                        st.success("✅ Cuidador atualizado!")
                                        st.rerun()
                                    else:
                                        st.error("Nome é obrigatório!")
                            with col_cancelar:
                                if st.form_submit_button("❌ Cancelar", use_container_width=True):
                                    st.session_state["editando_cuidador"] = None
                                    st.rerun()

                        st.markdown("---")
                        continue

                    # ============================================
                    # MODO VISUALIZAÇÃO
                    # ============================================
                    col1, col2, col3, col4, col5 = st.columns([3, 1, 1, 1, 1])

                    with col1:
                        st.markdown(
                            f'<div class="cuidador-card" style="border-left-color:{c["cor"]};">'
                            f'<b>{c["nome"]}</b>'
                            + (f' • 📞 {c["telefone"]}' if c.get('telefone') else '')
                            + '</div>',
                            unsafe_allow_html=True
                        )

                    with col2:
                        if c['ativo']:
                            st.markdown("**✅ Ativo**")
                        else:
                            st.markdown("**❌ Inativo**")

                    with col3:
                        if st.button("✏️", key=f"edit_{c['id']}", help="Editar"):
                            st.session_state["editando_cuidador"] = c['id']
                            st.rerun()

                    with col4:
                        if c['ativo']:
                            if st.button("Desativar", key=f"toggle_{c['id']}"):
                                repo.atualizar_cuidador(c['id'], ativo=False)
                                limpar_cache()
                                st.rerun()
                        else:
                            if st.button("Ativar", key=f"toggle_{c['id']}"):
                                repo.atualizar_cuidador(c['id'], ativo=True)
                                limpar_cache()
                                st.rerun()

                    with col5:
                        if st.button("🗑️", key=f"del_{c['id']}"):
                            repo.remover_cuidador(c['id'])
                            limpar_cache()
                            st.rerun()
        else:
            st.info("Nenhum cuidador cadastrado ainda.")

# ============================================
# TAB 3: CONFIGURAÇÕES (apenas admin)
# ============================================
if tab3 is not None:
    with tab3:
        st.markdown("### ⚙️ Configurações")

        st.markdown("#### Regras atuais")
        st.write(f"- Dias de descanso mínimo: **{RegrasEscala.DIAS_DESCANSO_MINIMO}**")
        st.write(f"- Máximo de turnos por semana: **{RegrasEscala.MAX_TURNOS_POR_SEMANA}**")

        st.markdown("---")
        st.markdown("#### Dados")
        st.write(f"- Cuidadores: {len(repo.listar_cuidadores())}")
        st.write(f"- Turnos: {len(repo.listar_turnos())}")

        st.markdown("---")

        # ⚠️ Botão de limpar tudo DESABILITADO temporariamente
        # Para reabilitar, descomente o bloco abaixo:
        #
        # if st.button("🗑️ Limpar TODOS os dados", type="secondary"):
        #     if st.checkbox("Confirmo que quero apagar tudo"):
        #         repo.limpar_tudo()
        #         limpar_cache()
        #         st.success("Dados apagados!")
        #         st.rerun()

        st.info("🔒 Função de limpeza temporariamente desabilitada")

# ============================================
# RODAPÉ
# ============================================
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#95a5a6; font-size:0.85em;'>"
    "👵 Escala da Vovó • Feito com carinho"
    "</div>",
    unsafe_allow_html=True
)