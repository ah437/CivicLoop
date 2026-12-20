// Business rule on u_civicloop_work_order. When: after. Insert: no. Update: yes.
// Writes one event to u_civicloop_event in the same transaction as the change, so no change is
// lost if CivicLoop cannot be reached. The scheduled job in send-events.js sends it.
(function executeRule(current, previous) {
    // Our own updates come from this account. Sending them back would start a loop.
    if (gs.getUserName() === 'civicloop.integration') return;

    var closedAsNotDone = ['NOT_FOUND', 'NOT_CITY_PROPERTY', 'NEED_MORE_DETAIL', 'OTHER_REASON'];
    var outcome = current.getValue('u_outcome_code');
    var event = null;
    if (current.u_target_division.changes() && !current.u_target_division.nil()) {
        event = 'order.wrong_division';
    } else if (current.state.changesTo('3')) {
        event = closedAsNotDone.indexOf(outcome) >= 0 ? 'order.cancelled' : 'order.completed';
    } else if (current.state.changesTo('2')) {
        event = 'order.started';
    } else if (current.u_accepted.changesTo(true)) {
        event = 'order.accepted';
    }
    if (!event) return;

    var sequence = parseInt(current.getValue('sys_mod_count'), 10);
    var body = {
        event: event,
        message_id: current.getUniqueValue() + '-' + sequence,
        occurred_at: new GlideDateTime().getValue().replace(' ', 'T') + 'Z',
        correlation_id: current.getValue('correlation_id'),
        order_id: current.getUniqueValue(),
        sequence: sequence
    };
    if (outcome) body.outcome_code = outcome;
    if (!current.u_note.nil()) body.note = current.getValue('u_note');
    if (event === 'order.wrong_division') {
        body.target_division = current.getValue('u_target_division');
        body.reason = current.getValue('u_move_reason');
    }
    var row = new GlideRecord('u_civicloop_event');
    row.initialize();
    row.setValue('u_body', JSON.stringify(body));
    row.setValue('u_state', 'waiting');
    row.setValue('u_tries', 0);
    row.insert();
})(current, previous);
