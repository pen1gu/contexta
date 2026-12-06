"""프로젝트의 하이라이트와 인원을 고른다."""

from __future__ import annotations

import streamlit as st

from ui.mock_data import Sport, find_sport
from ui.naver_sports import LoadedGame, load_game, roster_people
from ui.projects import (
    Project,
    TimelineEvent,
    add_roster_person,
    find_project,
    save_imported_game,
    update_selection,
)
from ui.routing import home_page


_HALF_LABELS = {"1": "전반", "2": "후반"}


def render() -> None:
    project = _current_project()
    if project is None:
        _go_home()
        return
    st.title("사진 분류")
    st.caption(project.name)
    sport = find_sport(project.sport_id)
    if sport is None:
        st.info("종목을 찾지 못했습니다.")
    else:
        _render_sport(sport)
    _render_timeline(project)
    _render_people(project)


def _current_project() -> Project | None:
    project_id = st.session_state.get("active_project_id")
    if not isinstance(project_id, str):
        return None
    return find_project(project_id)


def _go_home() -> None:
    target = home_page()
    if target is None:
        st.error("이동할 화면을 찾지 못했습니다.")
        return
    st.switch_page(target)


def _render_sport(sport: Sport) -> None:
    with st.container(border=True, key="card_classify_sport"):
        st.caption("종목")
        st.subheader(sport.name)


def _render_timeline(project: Project) -> None:
    chosen = set(project.highlight_ids)
    with st.container(border=True, key="card_timeline"):
        st.subheader("타임라인")
        if st.button(
            "직접 입력",
            key="open_game_import",
            type="secondary",
            use_container_width=True,
        ):
            st.session_state.pop("naver_preview", None)
            _import_dialog(project.project_id)
        if not project.timeline:
            st.info(
                "네이버 스포츠 경기 주소로 타임라인과 명단을 불러오거나, "
                "아래 인원 카드에서 선수를 직접 추가할 수 있습니다."
            )
        for event in project.timeline:
            selected = event.event_id in chosen
            marker, body = st.columns([1, 16], vertical_alignment="center")
            with marker:
                if selected:
                    st.markdown(
                        "<span class=\"contexta-dot\"></span>",
                        unsafe_allow_html=True,
                    )
            with body:
                if st.button(
                    _event_label(event),
                    key=f"highlight_{event.event_id}",
                    type="primary" if selected else "secondary",
                    use_container_width=True,
                ):
                    _save_highlight(project, event.event_id)


def _render_people(project: Project) -> None:
    if st.session_state.pop("clear_manual_person", False):
        st.session_state.manual_team = ""
        st.session_state.manual_number = ""
        st.session_state.manual_name = ""
    chosen = set(project.selected_people)
    with st.container(border=True, key="card_people"):
        st.subheader("인원")
        team = st.text_input("팀", key="manual_team", placeholder="팀 이름")
        number = st.text_input("등번호", key="manual_number", placeholder="선수 등번호")
        name = st.text_input("이름", key="manual_name", placeholder="선수 이름")
        if st.button("추가", key="add_person", type="secondary", use_container_width=True):
            _add_person(project, team, number, name)
        for person in project.roster:
            selected = person.person_id in chosen
            label = f"{person.team} {person.number} {person.name}"
            if st.button(
                label,
                key=f"person_{person.person_id}",
                type="primary" if selected else "secondary",
                use_container_width=True,
            ):
                _save_person(project, person.person_id)


@st.dialog("직접 입력")
def _import_dialog(project_id: str) -> None:
    st.caption(
        "네이버 스포츠 경기 URL을 입력하세요. "
        "예: https://m.sports.naver.com/game/202612050426223/preview"
    )
    url = st.text_input(
        "네이버 경기 주소",
        key="naver_game_url",
        placeholder="https://m.sports.naver.com/game/...",
    )
    if st.button(
        "불러오기",
        key="naver_fetch",
        type="primary",
        disabled=not url.strip(),
        use_container_width=True,
    ):
        _load_preview(url)
    preview = st.session_state.get("naver_preview")
    if not isinstance(preview, LoadedGame):
        return
    token = st.session_state.get("naver_preview_token")
    token_text = str(token) if isinstance(token, int) else "0"
    chosen: list[str] = []
    highlights = set(preview.highlight_ids)
    for event in preview.timeline:
        checked = st.checkbox(
            _event_label(event),
            value=event.event_id in highlights,
            key=f"naver_event_{token_text}_{event.event_id}",
        )
        if checked:
            chosen.append(event.event_id)
    _render_squads(preview)
    if st.button("저장", key="naver_save", type="primary", use_container_width=True):
        _save_preview(project_id, preview, tuple(chosen))


def _load_preview(url: str) -> None:
    try:
        loaded = load_game(url)
    except RuntimeError as error:
        st.session_state.pop("naver_preview", None)
        st.error(str(error))
        return
    token = st.session_state.get("naver_preview_token")
    st.session_state.naver_preview_token = token + 1 if isinstance(token, int) else 1
    st.session_state.naver_preview = loaded


def _save_preview(
    project_id: str,
    game: LoadedGame,
    highlight_ids: tuple[str, ...],
) -> None:
    try:
        save_imported_game(project_id, game.timeline, highlight_ids, roster_people(game))
    except RuntimeError as error:
        st.error(str(error))
        return
    st.session_state.pop("naver_preview", None)
    st.rerun()


def _render_squads(game: LoadedGame) -> None:
    for title, squad in (("홈", game.home), ("원정", game.away)):
        with st.container(border=True):
            st.markdown(f"**{title} {squad.team}**")
            st.caption(squad.formation)
            st.caption("선발")
            for person in squad.starters:
                st.write(f"{person.number} {person.name}")
            st.caption("후보")
            for person in squad.substitutes:
                st.write(f"{person.number} {person.name}")


def _add_person(project: Project, team: str, number: str, name: str) -> None:
    try:
        add_roster_person(project.project_id, team, number, name)
    except RuntimeError as error:
        st.error(str(error))
        return
    st.session_state.clear_manual_person = True
    st.rerun()


def _event_label(event: TimelineEvent) -> str:
    half = _HALF_LABELS.get(event.half, event.half)
    return f"{half} {event.minute} {event.text}".strip()


def _save_highlight(project: Project, event_id: str) -> None:
    update_selection(
        project.project_id,
        _toggled(project.highlight_ids, event_id),
        project.selected_people,
    )
    st.rerun()


def _save_person(project: Project, person_id: str) -> None:
    update_selection(
        project.project_id,
        project.highlight_ids,
        _toggled(project.selected_people, person_id),
    )
    st.rerun()


def _toggled(current: tuple[str, ...], item_id: str) -> tuple[str, ...]:
    if item_id in current:
        return tuple(current_id for current_id in current if current_id != item_id)
    return (*current, item_id)
