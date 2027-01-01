window.addEventListener("load", function () {
    // 画面要素の取得
    // 予定登録・編集フォーム
    const allDayCheckbox = document.querySelector("[name='all_day']");
    const startDateInput = document.getElementById("event-start-date");
    const startTimeInput = document.getElementById("event-start-time");
    const endDateInput = document.getElementById("event-end-date");
    const endTimeInput = document.getElementById("event-end-time");

    const calendarElement = document.querySelector("#calendar");
    const canEditEvent = calendarElement.dataset.canEditEvent === "true";
    const deleteEventForm = document.getElementById("event-delete-form");

    const cancellationListElement = document.getElementById(
        "cancellation-list",
    );

    const eventListElement = document.getElementById("event-list");
    const titleInput = document.querySelector("[name='title']");

    const repeatEndDateInput = document.querySelector("[name='stop']");

    const eventForm = document.getElementById("event-form");

    // 日付・時刻入力の共通設定
    flatpickr.localize(flatpickr.l10ns.ja);

    const datePickerConfig = {
        dateFormat: "Y-m-d",
        locale: "ja",
        position: "center",
    };

    const timePickerConfig = {
        enableTime: true,
        noCalendar: true,
        dateFormat: "H:i",
        time_24hr: true,
    };

    // カレンダーの共通設定
    const baseCalendarConfig = {
        locale: "ja",
        buttonIcons: true,
    };

    // 予定一覧・キャンセル一覧の共通設定
    const listCalendarConfig = {
        ...baseCalendarConfig,
        headerToolbar: {
            left: "prev,today,next",
            right: "listMonth,listWeek,listDay",
        },
        height: "40%",
        initialView: "listMonth",
    };

    // カレンダーの初期化
    // メインカレンダー
    const calendar = createCalendar(calendarElement, {
        ...baseCalendarConfig,

        headerToolbar: {
            start: "prev,next today",
            center: "title",
            end: "dayGridMonth,timeGridWeek,timeGridDay",
        },

        initialView: "dayGridMonth",
        selectable: canEditEvent,
        editable: canEditEvent,
        dayMaxEvents: true,
        events: events,
        eventClick: handleEventClick,
        select: handleDateSelect,
    });

    // イベント一覧
    const eventListCalendar = createCalendar(eventListElement, {
        ...listCalendarConfig,
        events: events,
        eventClick: handleEventClick,
    });

    // キャンセル一覧
    const cancellationListCalendar = createCalendar(cancellationListElement, {
        ...listCalendarConfig,
        events: events_cancel,

        eventClick: handleCancellationClick,
    });

    // イベントリスナーの登録
    allDayCheckbox?.addEventListener("click", updateTimeInputVisibility);

    // カレンダー共通処理

    function createCalendar(element, config) {
        // 描画処理
        const calendar = new FullCalendar.Calendar(element, config);

        calendar.render();

        return calendar;
    }

    function replaceCalendarEvents(targetCalendar, events) {
        // イベントを最新のデータに置き換える

        const eventSources = targetCalendar.getEventSources();

        eventSources.forEach((source) => {
            source.remove();
        });

        targetCalendar.addEventSource(events);
    }

    // 予定登録・編集フォームの制御
    function initializeDateTimeInputs(
        start,
        end,
        displayEndDate = end ?? start,
    ) {
        initializePicker(startDateInput, datePickerConfig, start);
        initializePicker(startTimeInput, timePickerConfig, start);

        initializePicker(endDateInput, datePickerConfig, displayEndDate);
        initializePicker(endTimeInput, timePickerConfig, end);

        initializePicker(repeatEndDateInput, datePickerConfig, displayEndDate);
    }

    function initializePicker(input, config, defaultDate) {
        flatpickr(input, {
            ...config,
            defaultDate,
        });
    }

    function updateTimeInputVisibility() {
        const display = allDayCheckbox.checked ? "none" : "inline";

        startTimeInput.style.display = display;
        endTimeInput.style.display = display;
    }

    function setAllDay(isAllDay) {
        // 終日イベントのチェックボックスを設定し、時刻入力欄の表示を更新する
        allDayCheckbox.checked = isAllDay;
        updateTimeInputVisibility();
    }

    function resetEventModal() {
        // 予定登録・編集フォームの初期化
        setAllDay(false);
        titleInput.value = "";
    }

    // イベントハンドラー
    function handleDateSelect(info) {
        if (!canEditEvent) {
            return;
        }
        resetEventModal();

        eventForm.action = edit_event;

        deleteEventForm.style.display = "none";

        setAllDay(info.allDay);

        const displayEndDate = new Date(info.end);

        // FullCalendarの選択終了日は範囲に含まれないため、表示用に1日前へ補正する
        if (info.allDay) {
            displayEndDate.setDate(displayEndDate.getDate() - 1);
        }

        initializeDateTimeInputs(info.start, info.end, displayEndDate);

        document.querySelector("#event-modal-button").click();
    }

    function handleEventClick(info) {
        // 予定編集フォームの表示
        if (!canEditEvent) {
            return;
        }

        const eventId = info.event.id;

        initializeDateTimeInputs(info.event.start, info.event.end);

        setAllDay(info.event.allDay);

        titleInput.value = info.event.title;

        const editEventUrl = edit_event.replace("0", eventId);

        eventForm.action = editEventUrl;
        // HTML側で作成したURLを編集してイベント削除のURLを作成する
        if (info.event.extendedProps.repeat) {
            document.querySelector("[name='cancel_dt']").value =
                startDateInput.value;
            deleteEventForm.action = event_repeat_cancel_url.replace(
                "0",
                eventId,
            );
        } else {
            deleteEventForm.action = delete_url.replace("0", eventId);
        }

        deleteEventForm.style.display = "";

        document.querySelector("#event-modal-button").click();
    }

    function handleCancellationClick(info) {
        if (!canEditEvent) {
            return;
        }

        const cancellationId = info.event.id;
        const csrfToken = Cookies.get("csrftoken");
        const url = event_repeat_cancel_delete_url.replace("0", cancellationId);

        const isConfirmed = confirm(
            "このイベントの繰り返しキャンセルを取り消しますか？",
        );
        if (isConfirmed) {
            const request = new XMLHttpRequest();

            request.open("POST", url);

            request.setRequestHeader("X-CSRFToken", csrfToken);

            request.send();

            request.onreadystatechange = function () {
                if (request.readyState === 4 && request.status === 200) {
                    const responseData = JSON.parse(request.responseText);

                    // 更新後の予定とキャンセル情報を取得
                    const updatedCancellations = JSON.parse(
                        responseData["events_cancel"],
                    );
                    const expandedEvents = JSON.parse(responseData["events"]);

                    // カレンダーの表示内容を更新
                    replaceCalendarEvents(
                        cancellationListCalendar,
                        updatedCancellations,
                    );
                    replaceCalendarEvents(calendar, expandedEvents);
                    replaceCalendarEvents(eventListCalendar, expandedEvents);
                }
            };
        }
    }
});
