// Scheduled script, every 30 seconds. Sends waiting events, oldest first.
// Uses the REST message "CivicLoop" with an OAuth 2.0 client-credentials profile.
(function sendEvents() {
    var row = new GlideRecord('u_civicloop_event');
    row.addQuery('u_state', 'waiting');
    row.orderBy('sys_created_on');
    row.setLimit(100);
    row.query();
    while (row.next()) {
        var tries = parseInt(row.getValue('u_tries'), 10) + 1;
        var status = 0;
        try {
            var message = new sn_ws.RESTMessageV2('CivicLoop', 'work_order_event');
            message.setRequestBody(row.getValue('u_body'));
            message.setHttpTimeout(10000);
            status = message.execute().getStatusCode();
        } catch (error) {
            gs.error('CivicLoop event ' + row.getUniqueValue() + ': ' + error);
        }
        row.setValue('u_tries', tries);
        row.setValue('u_last_status', status);
        if (status === 200) row.setValue('u_state', 'sent');
        // 422 means the data breaks a rule. A person must correct the work order.
        else if (status === 422 || tries >= 50) row.setValue('u_state', 'stopped');
        row.update();
        // No answer at all: stop here and keep the order of the events.
        if (status === 0 || status >= 500) return;
    }
})();
