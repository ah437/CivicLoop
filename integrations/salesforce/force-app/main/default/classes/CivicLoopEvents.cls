// Sends case events to CivicLoop after the case is saved, so a slow network never blocks an agent.
// Uses the named credential "CivicLoop", which holds the address and signs in with client credentials.
// The message number comes from the case, so sending again is always safe.
public with sharing class CivicLoopEvents implements Queueable, Database.AllowsCallouts {
    private static final Integer MAX_TRIES = 8;
    private final List<Map<String, Object>> messages;
    private final Integer attempt;

    public CivicLoopEvents(List<Map<String, Object>> messages, Integer attempt) {
        this.messages = messages;
        this.attempt = attempt;
    }

    public static Map<String, Object> created(Case c) {
        Map<String, Object> m = base(c, 'created');
        m.put('request_type', c.CivicLoop_Request_Type__c);
        m.put('location_key', c.CivicLoop_Location_Key__c);
        return m;
    }

    public static Map<String, Object> withdrawn(Case c) {
        return base(c, 'withdrawn');
    }

    private static Map<String, Object> base(Case c, String what) {
        return new Map<String, Object>{
            'event' => 'case.' + what,
            'message_id' => String.valueOf(c.Id) + '-' + what,
            'case_id' => String.valueOf(c.Id),
            'occurred_at' => Datetime.now().formatGmt('yyyy-MM-dd\'T\'HH:mm:ss\'Z\'')
        };
    }

    public void execute(QueueableContext context) {
        List<Map<String, Object>> again = new List<Map<String, Object>>();
        for (Map<String, Object> m : messages) {
            Integer status = send(m);
            if (status == 200) continue;
            // 422 means the data is wrong. Sending it again would fail again, so a person must look.
            if (status == 422 || attempt >= MAX_TRIES) {
                System.debug(LoggingLevel.ERROR, 'CivicLoop refused ' + m.get('message_id') + ' with ' + status);
            } else {
                again.add(m);
            }
        }
        if (!again.isEmpty()) {
            Integer minutes = Math.min(10, attempt);
            System.enqueueJob(new CivicLoopEvents(again, attempt + 1), minutes);
        }
    }

    private static Integer send(Map<String, Object> m) {
        HttpRequest request = new HttpRequest();
        request.setEndpoint('callout:CivicLoop/v1/events/cases');
        request.setMethod('POST');
        request.setHeader('Content-Type', 'application/json');
        request.setTimeout(10000);
        request.setBody(JSON.serialize(m));
        try {
            return new Http().send(request).getStatusCode();
        } catch (System.CalloutException e) {
            return 0;
        }
    }
}
