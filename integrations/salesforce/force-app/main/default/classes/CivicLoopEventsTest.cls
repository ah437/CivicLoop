@IsTest
private class CivicLoopEventsTest {
    private class Answer implements HttpCalloutMock {
        private final Integer status;
        public List<String> bodies = new List<String>();
        Answer(Integer status) { this.status = status; }
        public HttpResponse respond(HttpRequest request) {
            bodies.add(request.getBody());
            HttpResponse r = new HttpResponse();
            r.setStatusCode(status);
            return r;
        }
    }

    private static Case newCase() {
        return new Case(Subject = 'Test', CivicLoop_Request_Type__c = 'BIN_NOT_COLLECTED', CivicLoop_Location_Key__c = '1 Test Street');
    }

    @IsTest
    static void newCaseSendsOneEvent() {
        Answer answer = new Answer(200);
        Test.setMock(HttpCalloutMock.class, answer);
        Test.startTest();
        insert newCase();
        Test.stopTest();
        Assert.areEqual(1, answer.bodies.size());
        Assert.isTrue(answer.bodies[0].contains('case.created'));
    }

    @IsTest
    static void withdrawingSendsOneEventOnce() {
        Case c = newCase();
        insert c;
        Answer answer = new Answer(200);
        Test.setMock(HttpCalloutMock.class, answer);
        Test.startTest();
        c.CivicLoop_Withdrawn__c = true;
        update c;
        update c;
        Test.stopTest();
        Integer sent = 0;
        for (String body : answer.bodies) if (body.contains('case.withdrawn')) sent++;
        Assert.areEqual(1, sent);
    }

    @IsTest
    static void ordinaryCasesAreLeftAlone() {
        Answer answer = new Answer(200);
        Test.setMock(HttpCalloutMock.class, answer);
        Test.startTest();
        insert new Case(Subject = 'Not a 311 case');
        Test.stopTest();
        Assert.areEqual(0, answer.bodies.size());
    }

    @IsTest
    static void closingWithoutAnOutcomeIsRefused() {
        Test.setMock(HttpCalloutMock.class, new Answer(200));
        Case c = newCase();
        c.CivicLoop_Reference__c = 'CL-2026-001001';
        insert c;
        c.Status = 'Closed';
        Database.SaveResult result = Database.update(c, false);
        Assert.isFalse(result.isSuccess());
    }
}
