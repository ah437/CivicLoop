// Tells CivicLoop about new and withdrawn cases. One job per transaction, however many cases change.
trigger CivicLoopCase on Case (after insert, after update) {
    List<Map<String, Object>> messages = new List<Map<String, Object>>();
    for (Case c : Trigger.new) {
        if (c.CivicLoop_Request_Type__c == null) continue;
        Case before = Trigger.isUpdate ? Trigger.oldMap.get(c.Id) : null;
        if (before == null) {
            messages.add(CivicLoopEvents.created(c));
        } else if (c.CivicLoop_Withdrawn__c && !before.CivicLoop_Withdrawn__c) {
            messages.add(CivicLoopEvents.withdrawn(c));
        }
    }
    if (!messages.isEmpty()) System.enqueueJob(new CivicLoopEvents(messages, 1));
}
