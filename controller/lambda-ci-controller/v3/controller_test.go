package main

import (
	"context"
	"log/slog"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/actions/scaleset"
)

func testPolicy() controllerPolicy {
	return controllerPolicy{
		SchemaVersion:                1,
		RunnerClassID:                "workspace-control-control-small-v1",
		Repository:                   "adamtrott78/workspace-control",
		ScaleSetName:                 "lambda-v3-wc-control",
		RunnerPrefix:                 "lambda-v3-wc-control-",
		MaxRunners:                   1,
		ControlPlaneGenerationSHA256: strings.Repeat("a", 64),
		ControllerPolicySHA256:       strings.Repeat("b", 64),
		TrustedWorkflows: []trustedWorkflow{{
			RouteID:                     "control",
			Path:                        ".github/workflows/control.yml",
			DefaultBranch:               "main",
			BlobSHA:                     strings.Repeat("c", 40),
			CompileTimeJobKey:           "control",
			CompileTimeTopLevelJobCount: 1,
			AllowedEvents:               []string{"issue_comment"},
			AllowedActorLogins:          []string{"adamtrott78"},
		}},
	}
}

type memoryLedger struct {
	mu      sync.Mutex
	records map[int64]jobRecord
}

func newMemoryLedger() *memoryLedger {
	return &memoryLedger{records: map[int64]jobRecord{}}
}

func (m *memoryLedger) List() ([]jobRecord, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	out := make([]jobRecord, 0, len(m.records))
	for _, record := range m.records {
		out = append(out, record)
	}
	return out, nil
}

func (m *memoryLedger) Get(id int64) (jobRecord, bool, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	record, ok := m.records[id]
	return record, ok, nil
}

func (m *memoryLedger) Put(record jobRecord) error {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.records[record.RunnerRequestID] = record
	return nil
}

type fakeVerifier struct {
	trusted          bool
	reason           string
	err              error
	discovered       []verifiedJob
	discoverySafe    bool
	discoveryReason  string
	discoveryErr     error
	discoveryCalls   int
}

func (f *fakeVerifier) Verify(
	_ context.Context,
	job *scaleset.JobMessageBase,
) (verifiedJob, bool, string, error) {
	if f.err != nil {
		return verifiedJob{}, false, "", f.err
	}
	if !f.trusted {
		return verifiedJob{}, false, f.reason, nil
	}
	return verifiedJob{
		RunnerRequestID:      job.RunnerRequestID,
		AuthoritySource:      "BROKER_JOB_AVAILABLE",
		WorkflowRunID:        job.WorkflowRunID,
		WorkflowPath:         ".github/workflows/control.yml",
		WorkflowBlobSHA:      strings.Repeat("c", 40),
		ActorLogin:           "adamtrott78",
		TriggeringActorLogin: "adamtrott78",
		EventName:            "issue_comment",
	}, true, "", nil
}

func (f *fakeVerifier) DiscoverTrustedDemand(
	_ context.Context,
) ([]verifiedJob, bool, string, error) {
	f.discoveryCalls++
	if f.discoveryErr != nil {
		return nil, false, "", f.discoveryErr
	}
	return append([]verifiedJob(nil), f.discovered...), f.discoverySafe, f.discoveryReason, nil
}

type fakeSession struct {
	acquireCalls [][]int64
}

func (f *fakeSession) AcquireJobs(
	_ context.Context,
	ids []int64,
) ([]int64, error) {
	copyIDs := append([]int64(nil), ids...)
	f.acquireCalls = append(f.acquireCalls, copyIDs)
	return copyIDs, nil
}

type fakeJIT struct {
	events      *[]string
	nextID      int
	removeCalls []int64
}

func (f *fakeJIT) GenerateJitRunnerConfig(
	_ context.Context,
	settings *scaleset.RunnerScaleSetJitRunnerSetting,
	_ int,
) (*scaleset.RunnerScaleSetJitRunnerConfig, error) {
	*f.events = append(*f.events, "jit:"+settings.Name)
	f.nextID++
	return &scaleset.RunnerScaleSetJitRunnerConfig{
		Runner: &scaleset.RunnerReference{
			ID:   f.nextID,
			Name: settings.Name,
		},
		EncodedJITConfig: "encoded-jit",
	}, nil
}

func (f *fakeJIT) RemoveRunner(_ context.Context, id int64) error {
	f.removeCalls = append(f.removeCalls, id)
	*f.events = append(*f.events, "remove")
	return nil
}

type fakeRoot struct {
	events          *[]string
	reserveStatus   string
	statusByRequest map[string]string
	reserveIDs      []string
	launchIDs       []string
}

func newFakeRoot(events *[]string) *fakeRoot {
	return &fakeRoot{
		events:          events,
		statusByRequest: map[string]string{},
	}
}

func (f *fakeRoot) Reserve(
	_ context.Context,
	requestID string,
	runnerName string,
) (capacityResponse, error) {
	*f.events = append(*f.events, "reserve:"+runnerName)
	f.reserveIDs = append(f.reserveIDs, requestID)
	status := f.reserveStatus
	if status == "" {
		status = "RESERVED"
	}
	if status == "RESERVED" {
		f.statusByRequest[requestID] = "RESERVED"
	}
	return capacityResponse{
		SchemaVersion: 3,
		Operation:     "RESERVE_RESULT",
		Status:        status,
		RequestID:     requestID,
	}, nil
}

func (f *fakeRoot) Launch(
	_ context.Context,
	requestID string,
	runnerName string,
	_ string,
) (capacityResponse, error) {
	*f.events = append(*f.events, "launch:"+runnerName)
	f.launchIDs = append(f.launchIDs, requestID)
	f.statusByRequest[requestID] = "PREPARING"
	return capacityResponse{
		SchemaVersion: 3,
		Operation:     "LAUNCH_RESULT",
		Status:        "PREPARING",
		RequestID:     requestID,
	}, nil
}

func (f *fakeRoot) Status(
	_ context.Context,
	requestID string,
) (capacityResponse, error) {
	status := f.statusByRequest[requestID]
	if status == "" {
		status = "MISSING"
	}
	return capacityResponse{
		SchemaVersion: 3,
		Operation:     "STATUS_RESULT",
		Status:        status,
		RequestID:     requestID,
	}, nil
}

func (f *fakeRoot) Cancel(
	_ context.Context,
	requestID string,
) (capacityResponse, error) {
	status := f.statusByRequest[requestID]
	if status == "RESERVED" {
		f.statusByRequest[requestID] = "CANCELED"
		return capacityResponse{
			SchemaVersion: 3,
			Operation:     "CANCEL_RESULT",
			Status:        "CANCELED",
			RequestID:     requestID,
		}, nil
	}
	return capacityResponse{
		SchemaVersion: 3,
		Operation:     "CANCEL_RESULT",
		Status:        "NOT_CANCELABLE",
		RequestID:     requestID,
	}, nil
}

func testScaler(
	verifier jobVerifier,
	ledger ledgerStore,
	session jobAcquirer,
	jit runnerJITClient,
	root capacityClient,
) *v3Scaler {
	return &v3Scaler{
		policy:     testPolicy(),
		verifier:   verifier,
		ledger:     ledger,
		session:    session,
		jit:        jit,
		root:       root,
		scaleSetID: 7,
		logger:     slog.New(slog.DiscardHandler),
		now:        func() time.Time { return time.Date(2026, 10, 30, 0, 0, 0, 0, time.UTC) },
	}
}

func available(id, runID int64) *scaleset.JobAvailable {
	return &scaleset.JobAvailable{
		JobMessageBase: scaleset.JobMessageBase{
			JobMessageType: scaleset.JobMessageType{
				MessageType: scaleset.MessageTypeJobAvailable,
			},
			RunnerRequestID: id,
			OwnerName:       "adamtrott78",
			RepositoryName:  "workspace-control",
			WorkflowRunID:   runID,
			EventName:       "issue_comment",
			JobWorkflowRef:  "adamtrott78/workspace-control/.github/workflows/control.yml@refs/heads/main",
			RequestLabels:   []string{"lambda-v3-wc-control"},
			JobDisplayName:  "attacker-controlled text that must carry no authority",
		},
	}
}

func assigned(id, runID int64) *scaleset.JobAssigned {
	return &scaleset.JobAssigned{
		JobMessageBase: scaleset.JobMessageBase{
			JobMessageType: scaleset.JobMessageType{
				MessageType: scaleset.MessageTypeJobAssigned,
			},
			RunnerRequestID: id,
			OwnerName:       "adamtrott78",
			RepositoryName:  "workspace-control",
			WorkflowRunID:   runID,
			EventName:       "issue_comment",
			JobWorkflowRef:  "adamtrott78/workspace-control/.github/workflows/control.yml@refs/heads/main",
			RequestLabels:   []string{"lambda-v3-wc-control"},
		},
	}
}

func TestProductionV3SourceDoesNotReadDisplayOrCandidateAuthority(t *testing.T) {
	for _, path := range []string{"controller.go", "main.go"} {
		raw, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		source := string(raw)
		for _, forbidden := range []string{
			".JobDisplayName",
			"PRNumber",
			"CandidateSHA",
			"workloadForDisplayClaim",
		} {
			if strings.Contains(source, forbidden) {
				t.Fatalf("%s contains forbidden authority parser token %q", path, forbidden)
			}
		}
	}
}

func TestTrustedAvailableIsAcquiredBeforeCapacityButNotProvisionedUntilAssignedCount(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	session := &fakeSession{}
	jit := &fakeJIT{events: &events}
	root := newFakeRoot(&events)
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		session,
		jit,
		root,
	)

	err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 0},
		JobAvailableMessages: []*scaleset.JobAvailable{available(11, 101)},
	})
	if err != nil {
		t.Fatal(err)
	}
	if len(session.acquireCalls) != 1 || len(session.acquireCalls[0]) != 1 || session.acquireCalls[0][0] != 11 {
		t.Fatalf("trusted scheduler job not acquired exactly once: %#v", session.acquireCalls)
	}
	if len(events) != 0 {
		t.Fatalf("capacity provisioned before TotalAssignedJobs authority: %#v", events)
	}

	err = scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	})
	if err != nil {
		t.Fatal(err)
	}
	if len(events) != 3 {
		t.Fatalf("unexpected provision sequence: %#v", events)
	}
	if !strings.HasPrefix(events[0], "reserve:") ||
		!strings.HasPrefix(events[1], "jit:") ||
		!strings.HasPrefix(events[2], "launch:") {
		t.Fatalf("must preserve RESERVE -> JIT -> LAUNCH, got %#v", events)
	}
}

func TestAnomalousAvailableIsAckLocalWithoutAcquireOrProvision(t *testing.T) {
	events := []string{}
	session := &fakeSession{}
	scaler := testScaler(
		&fakeVerifier{trusted: false, reason: "workflow blob mismatch"},
		newMemoryLedger(),
		session,
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)
	err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
		JobAvailableMessages: []*scaleset.JobAvailable{available(12, 102)},
	})
	if err != nil {
		t.Fatal(err)
	}
	if len(session.acquireCalls) != 0 || len(events) != 0 {
		t.Fatalf("untrusted work reached scheduler/root authority")
	}
}

func TestBusyIsCapacityLocalAndNeverGeneratesJIT(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	session := &fakeSession{}
	root := newFakeRoot(&events)
	root.reserveStatus = "BUSY"
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		session,
		&fakeJIT{events: &events},
		root,
	)
	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 0},
		JobAvailableMessages: []*scaleset.JobAvailable{available(13, 103)},
	}); err != nil {
		t.Fatal(err)
	}
	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}
	if len(events) != 1 || !strings.HasPrefix(events[0], "reserve:") {
		t.Fatalf("BUSY must stop before JIT: %#v", events)
	}
	record, ok, _ := ledger.Get(13)
	if !ok || record.State != "WAITING_CAPACITY" {
		t.Fatalf("BUSY must remain request-local waiting state: %#v", record)
	}
}

func TestAssignedMessageWithoutAvailableNeverReconstructsSchedulerAuthority(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)
	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics:          &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
		JobAssignedMessages: []*scaleset.JobAssigned{assigned(14, 104)},
	}); err != nil {
		t.Fatal(err)
	}
	if _, ok, _ := ledger.Get(14); ok {
		t.Fatal("standalone JobAssigned reconstructed scheduler authority")
	}
	if len(events) != 0 {
		t.Fatalf("standalone JobAssigned reached root capacity: %#v", events)
	}
}

func TestZeroIDAssignedMessageIsStableNoop(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)
	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics:          &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
		JobAssignedMessages: []*scaleset.JobAssigned{assigned(0, 0)},
	}); err != nil {
		t.Fatal(err)
	}
	records, err := ledger.List()
	if err != nil {
		t.Fatal(err)
	}
	if len(records) != 0 || len(events) != 0 {
		t.Fatalf("zero-id JobAssigned created authority: records=%#v events=%#v", records, events)
	}
}

func TestSchedulerAdvertisedCapacityMatchesClassCapacity(t *testing.T) {
	policy := testPolicy()
	if got := schedulerAdvertisedMaxCapacity(policy); got != policy.MaxRunners {
		t.Fatalf("scheduler capacity must match class capacity: got=%d want=%d", got, policy.MaxRunners)
	}
}


func restDiscoveredJob(jobID, runID int64) verifiedJob {
	return verifiedJob{
		RunnerRequestID:      jobID,
		GitHubJobID:          jobID,
		AuthoritySource:      "REST_ACTIVE_JOB_SET",
		WorkflowRunID:        runID,
		WorkflowPath:         ".github/workflows/control.yml",
		WorkflowBlobSHA:      strings.Repeat("c", 40),
		ActorLogin:           "adamtrott78",
		TriggeringActorLogin: "adamtrott78",
		EventName:            "issue_comment",
	}
}

func TestRestDiscoverySkippedWhenOutstandingAuthorityCoversAssignedDemand(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	policy := testPolicy()
	root := newFakeRoot(&events)

	activeJob := restDiscoveredJob(9001, 1901)
	activeRecord, err := newJobRecord(policy, activeJob, "PREPARING", time.Now())
	if err != nil {
		t.Fatal(err)
	}
	activeRecord.SchedulerState = "STARTED"
	activeRecord.LastRootStatus = "PREPARING"
	root.statusByRequest[activeRecord.RequestID] = "PREPARING"
	if err := ledger.Put(activeRecord); err != nil {
		t.Fatal(err)
	}

	verifier := &fakeVerifier{
		discoverySafe: true,
		discovered:    []verifiedJob{restDiscoveredJob(9002, 1902)},
	}
	scaler := testScaler(
		verifier,
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		root,
	)

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}
	if verifier.discoveryCalls != 0 {
		t.Fatalf("REST discovery ran despite fully covered assigned demand: calls=%d", verifier.discoveryCalls)
	}
	if len(events) != 0 {
		t.Fatalf("covered assigned demand created extra capacity: %#v", events)
	}
	current, ok, err := ledger.Get(activeJob.GitHubJobID)
	if err != nil || !ok {
		t.Fatalf("active authority record missing: ok=%v err=%v", ok, err)
	}
	if current.State != "PREPARING" || current.LastRootStatus != "PREPARING" {
		t.Fatalf("active authority drifted while suppressing REST: %#v", current)
	}
}

func TestRestAttestedAssignedDemandProvisionsWithoutBrokerIDs(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	session := &fakeSession{}
	verifier := &fakeVerifier{
		discoverySafe: true,
		discovered:    []verifiedJob{restDiscoveredJob(9001, 1901)},
	}
	scaler := testScaler(
		verifier,
		ledger,
		session,
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics:          &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
		JobAssignedMessages: []*scaleset.JobAssigned{assigned(0, 0)},
	}); err != nil {
		t.Fatal(err)
	}
	if verifier.discoveryCalls != 1 {
		t.Fatalf("REST demand discovery calls=%d want=1", verifier.discoveryCalls)
	}
	if len(session.acquireCalls) != 0 {
		t.Fatalf("REST-assigned fallback must not call AcquireJobs: %#v", session.acquireCalls)
	}
	if len(events) != 3 ||
		!strings.HasPrefix(events[0], "reserve:") ||
		!strings.HasPrefix(events[1], "jit:") ||
		!strings.HasPrefix(events[2], "launch:") {
		t.Fatalf("REST-attested demand must preserve RESERVE -> JIT -> LAUNCH: %#v", events)
	}
	record, ok, err := ledger.Get(9001)
	if err != nil || !ok {
		t.Fatalf("REST-attested authority record missing: ok=%v err=%v", ok, err)
	}
	if record.GitHubJobID != 9001 ||
		record.AuthoritySource != "REST_ACTIVE_JOB_SET" ||
		record.WorkflowRunID != 1901 ||
		record.SchedulerState != "REST_ATTESTED_ASSIGNED" {
		t.Fatalf("REST-attested authority record mismatch: %#v", record)
	}
}

func TestRestAttestedQueuedDemandProvidesCapacityFloorWhenAssignedCountFallsToZero(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	verifier := &fakeVerifier{
		discoverySafe: true,
		discovered:    []verifiedJob{restDiscoveredJob(9001, 1901)},
	}
	scaler := testScaler(
		verifier,
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 0},
	}); err != nil {
		t.Fatal(err)
	}
	if verifier.discoveryCalls != 1 {
		t.Fatalf("REST demand discovery calls=%d want=1", verifier.discoveryCalls)
	}
	if len(events) != 3 ||
		!strings.HasPrefix(events[0], "reserve:") ||
		!strings.HasPrefix(events[1], "jit:") ||
		!strings.HasPrefix(events[2], "launch:") {
		t.Fatalf("trusted queued REST demand must preserve RESERVE -> JIT -> LAUNCH: %#v", events)
	}
	record, ok, err := ledger.Get(9001)
	if err != nil || !ok {
		t.Fatalf("REST queued demand record missing: ok=%v err=%v", ok, err)
	}
	if record.State != "PREPARING" ||
		record.AuthoritySource != "REST_ACTIVE_JOB_SET" ||
		record.SchedulerState != "REST_ATTESTED_ASSIGNED" {
		t.Fatalf("REST queued demand record mismatch: %#v", record)
	}
}

func TestRestDemandRefreshesCompletedRootRecordBeforeCountingOutstandingCapacity(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	policy := testPolicy()
	root := newFakeRoot(&events)

	oldJob := restDiscoveredJob(9001, 1901)
	oldRecord, err := newJobRecord(policy, oldJob, "PREPARING", time.Now())
	if err != nil {
		t.Fatal(err)
	}
	oldRecord.SchedulerState = "COMPLETED"
	oldRecord.LastRootStatus = "PREPARING"
	root.statusByRequest[oldRecord.RequestID] = "COMPLETED"
	if err := ledger.Put(oldRecord); err != nil {
		t.Fatal(err)
	}

	freshJob := restDiscoveredJob(9002, 1902)
	verifier := &fakeVerifier{
		discoverySafe: true,
		discovered:    []verifiedJob{freshJob},
	}
	scaler := testScaler(
		verifier,
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		root,
	)

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}

	completed, ok, err := ledger.Get(oldJob.GitHubJobID)
	if err != nil || !ok {
		t.Fatalf("old REST record missing: ok=%v err=%v", ok, err)
	}
	if completed.State != "COMPLETED" || completed.LastRootStatus != "COMPLETED" {
		t.Fatalf("old root-completed record was not refreshed before demand: %#v", completed)
	}

	fresh, ok, err := ledger.Get(freshJob.GitHubJobID)
	if err != nil || !ok {
		t.Fatalf("fresh REST demand was not admitted in same scale cycle: ok=%v err=%v", ok, err)
	}
	if fresh.State != "PREPARING" || fresh.LastRootStatus != "PREPARING" {
		t.Fatalf("fresh REST demand did not launch after capacity refresh: %#v", fresh)
	}
	if fresh.AuthoritySource != "REST_ACTIVE_JOB_SET" {
		t.Fatalf("fresh REST authority source drifted: %#v", fresh)
	}
	if len(events) != 3 ||
		!strings.HasPrefix(events[0], "reserve:") ||
		!strings.HasPrefix(events[1], "jit:") ||
		!strings.HasPrefix(events[2], "launch:") {
		t.Fatalf("fresh REST demand did not execute RESERVE -> JIT -> LAUNCH: %#v", events)
	}
}

func TestRestStillQueuedJobRevivesTerminalLocalRecordWithFreshProvisionIdentity(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	policy := testPolicy()
	job := restDiscoveredJob(9001, 1901)
	record, err := newJobRecord(policy, job, "COMPLETED", time.Now())
	if err != nil {
		t.Fatal(err)
	}
	record.SchedulerState = "COMPLETED"
	record.LastRootStatus = "COMPLETED"
	oldRequestID := record.RequestID
	oldRunnerName := record.RunnerName
	if err := ledger.Put(record); err != nil {
		t.Fatal(err)
	}

	verifier := &fakeVerifier{
		discoverySafe: true,
		discovered:    []verifiedJob{job},
	}
	scaler := testScaler(
		verifier,
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}

	current, ok, err := ledger.Get(job.GitHubJobID)
	if err != nil || !ok {
		t.Fatalf("revived REST job missing: ok=%v err=%v", ok, err)
	}
	if current.ProvisionAttempt != 1 {
		t.Fatalf("provision attempt=%d want=1", current.ProvisionAttempt)
	}
	if current.RequestID == oldRequestID || current.RunnerName == oldRunnerName {
		t.Fatalf(
			"revival reused stale provision identity request=%s runner=%s",
			current.RequestID,
			current.RunnerName,
		)
	}
	if current.SchedulerState != "REST_ATTESTED_QUEUED_RETRY" {
		t.Fatalf("scheduler state=%q want REST_ATTESTED_QUEUED_RETRY", current.SchedulerState)
	}
	if current.State != "PREPARING" || current.LastRootStatus != "PREPARING" {
		t.Fatalf("revived job did not re-enter launch flow: %#v", current)
	}
	if len(events) != 3 ||
		!strings.HasPrefix(events[0], "reserve:") ||
		!strings.HasPrefix(events[1], "jit:") ||
		!strings.HasPrefix(events[2], "launch:") {
		t.Fatalf("revived job did not execute fresh RESERVE -> JIT -> LAUNCH: %#v", events)
	}
}

func TestRestDiscoveryDoesNotReviveTerminalRestRecordWithMismatchedProvenance(t *testing.T) {
	for _, tc := range []struct {
		name   string
		mutate func(*jobRecord)
	}{
		{
			name: "runner request id",
			mutate: func(record *jobRecord) {
				record.RunnerRequestID++
			},
		},
		{
			name: "github job id positive drift",
			mutate: func(record *jobRecord) {
				record.GitHubJobID++
			},
		},
		{
			name: "github job id zero drift",
			mutate: func(record *jobRecord) {
				record.GitHubJobID = 0
			},
		},
		{
			name: "workflow run id",
			mutate: func(record *jobRecord) {
				record.WorkflowRunID++
			},
		},
		{
			name: "workflow path",
			mutate: func(record *jobRecord) {
				record.WorkflowPath = ".github/workflows/other.yml"
			},
		},
		{
			name: "workflow blob sha",
			mutate: func(record *jobRecord) {
				record.WorkflowBlobSHA = strings.Repeat("d", 40)
			},
		},
	} {
		t.Run(tc.name, func(t *testing.T) {
			events := []string{}
			ledger := newMemoryLedger()
			policy := testPolicy()
			job := restDiscoveredJob(9001, 1901)
			record, err := newJobRecord(policy, job, "COMPLETED", time.Now())
			if err != nil {
				t.Fatal(err)
			}
			record.SchedulerState = "COMPLETED"
			record.LastRootStatus = "COMPLETED"
			tc.mutate(&record)
			original := record
			if err := ledger.Put(record); err != nil {
				t.Fatal(err)
			}

			scaler := testScaler(
				&fakeVerifier{
					discoverySafe: true,
					discovered:    []verifiedJob{job},
				},
				ledger,
				&fakeSession{},
				&fakeJIT{events: &events},
				newFakeRoot(&events),
			)

			if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
				Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
			}); err != nil {
				t.Fatal(err)
			}
			if len(events) != 0 {
				t.Fatalf("mismatched REST provenance reached root/JIT authority: %#v", events)
			}
			current, ok, err := ledger.Get(original.RunnerRequestID)
			if err != nil || !ok {
				t.Fatalf("terminal REST record missing: ok=%v err=%v", ok, err)
			}
			if current != original {
				t.Fatalf("mismatched REST provenance mutated durable record:\n got=%#v\nwant=%#v", current, original)
			}
		})
	}
}

func TestRestDiscoveryDoesNotReviveTerminalNonRestAuthority(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	policy := testPolicy()
	job := restDiscoveredJob(9001, 1901)
	record, err := newJobRecord(policy, job, "COMPLETED", time.Now())
	if err != nil {
		t.Fatal(err)
	}
	record.AuthoritySource = "BROKER_JOB_AVAILABLE"
	record.SchedulerState = "COMPLETED"
	oldRequestID := record.RequestID
	if err := ledger.Put(record); err != nil {
		t.Fatal(err)
	}

	scaler := testScaler(
		&fakeVerifier{
			discoverySafe: true,
			discovered:    []verifiedJob{job},
		},
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}
	if len(events) != 0 {
		t.Fatalf("non-REST terminal authority was incorrectly revived: %#v", events)
	}
	current, ok, err := ledger.Get(job.GitHubJobID)
	if err != nil || !ok {
		t.Fatalf("terminal record missing: ok=%v err=%v", ok, err)
	}
	if current.State != "COMPLETED" ||
		current.SchedulerState != "COMPLETED" ||
		current.RequestID != oldRequestID ||
		current.ProvisionAttempt != 0 {
		t.Fatalf("non-REST terminal record changed: %#v", current)
	}
}

func TestUnsafeRestTargetDemandNeverReachesRoot(t *testing.T) {
	events := []string{}
	verifier := &fakeVerifier{
		discoverySafe:   false,
		discoveryReason: "target-label run is untrusted",
	}
	scaler := testScaler(
		verifier,
		newMemoryLedger(),
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}
	if verifier.discoveryCalls != 1 {
		t.Fatalf("REST demand discovery calls=%d want=1", verifier.discoveryCalls)
	}
	if len(events) != 0 {
		t.Fatalf("unsafe REST demand reached root authority: %#v", events)
	}
}

func TestRestDemandWaitsForEvidenceConvergence(t *testing.T) {
	events := []string{}
	verifier := &fakeVerifier{discoverySafe: true}
	scaler := testScaler(
		verifier,
		newMemoryLedger(),
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}
	if verifier.discoveryCalls != 1 {
		t.Fatalf("REST demand discovery calls=%d want=1", verifier.discoveryCalls)
	}
	if len(events) != 0 {
		t.Fatalf("capacity mutated before REST evidence converged: %#v", events)
	}
}

func TestAvailableRedeliveryDoesNotAcquireOrProvisionTwice(t *testing.T) {
	events := []string{}
	session := &fakeSession{}
	ledger := newMemoryLedger()
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		session,
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)
	msg := &scaleset.RunnerScaleSetMessage{
		Statistics:           &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 0},
		JobAvailableMessages: []*scaleset.JobAvailable{available(15, 105)},
	}
	if err := scaler.Scale(context.Background(), msg); err != nil {
		t.Fatal(err)
	}
	if err := scaler.Scale(context.Background(), msg); err != nil {
		t.Fatal(err)
	}
	if len(session.acquireCalls) != 1 {
		t.Fatalf("redelivery reacquired trusted job: %#v", session.acquireCalls)
	}
	if len(events) != 0 {
		t.Fatalf("redelivery invented capacity without assigned count: %#v", events)
	}
}

func TestCrashAfterJITBeforeLaunchRemovesOrphanThenRegenerates(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	jit := &fakeJIT{events: &events}
	root := newFakeRoot(&events)
	policy := testPolicy()
	job := verifiedJob{
		RunnerRequestID: 16,
		WorkflowRunID:   106,
		WorkflowPath:    ".github/workflows/control.yml",
		WorkflowBlobSHA: strings.Repeat("c", 40),
	}
	record, err := newJobRecord(policy, job, "JIT_REGISTERED", time.Now())
	if err != nil {
		t.Fatal(err)
	}
	record.JITRunnerID = 99
	record.JITSHA256 = strings.Repeat("d", 64)
	root.statusByRequest[record.RequestID] = "RESERVED"
	if err := ledger.Put(record); err != nil {
		t.Fatal(err)
	}
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		&fakeSession{},
		jit,
		root,
	)
	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}
	if len(jit.removeCalls) != 1 || jit.removeCalls[0] != 99 {
		t.Fatalf("orphan JIT not removed exactly: %#v", jit.removeCalls)
	}
	if len(events) < 3 || events[0] != "remove" || !strings.HasPrefix(events[1], "jit:") || !strings.HasPrefix(events[2], "launch:") {
		t.Fatalf("unexpected recovery sequence: %#v", events)
	}
}

func TestCanceledReservationUsesFreshProvisionIdentity(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	root := newFakeRoot(&events)
	policy := testPolicy()
	job := verifiedJob{
		RunnerRequestID: 17,
		WorkflowRunID:   107,
		WorkflowPath:    ".github/workflows/control.yml",
		WorkflowBlobSHA: strings.Repeat("c", 40),
	}
	record, err := newJobRecord(policy, job, "RESERVED", time.Now())
	if err != nil {
		t.Fatal(err)
	}
	oldRequestID := record.RequestID
	root.statusByRequest[oldRequestID] = "CANCELED"
	if err := ledger.Put(record); err != nil {
		t.Fatal(err)
	}
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		root,
	)
	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	}); err != nil {
		t.Fatal(err)
	}
	current, _, _ := ledger.Get(17)
	if current.ProvisionAttempt != 1 || current.RequestID == oldRequestID {
		t.Fatalf("expired/canceled root reservation did not mint fresh identity: %#v", current)
	}
	if len(root.reserveIDs) != 1 || root.reserveIDs[0] != current.RequestID {
		t.Fatalf("fresh request identity was not reserved: %#v", root.reserveIDs)
	}
}

func TestTerminalRecordFromPriorPolicyGenerationIsInert(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	policy := testPolicy()
	job := verifiedJob{
		RunnerRequestID: 1801,
		WorkflowRunID:   10801,
		WorkflowPath:    ".github/workflows/control.yml",
		WorkflowBlobSHA: strings.Repeat("c", 40),
	}
	record, err := newJobRecord(policy, job, "COMPLETED", time.Now())
	if err != nil {
		t.Fatal(err)
	}
	record.ControllerPolicySHA256 = strings.Repeat("e", 64)
	if err := ledger.Put(record); err != nil {
		t.Fatal(err)
	}
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)
	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 0},
	}); err != nil {
		t.Fatalf("terminal prior-generation history must be inert: %v", err)
	}
	if len(events) != 0 {
		t.Fatalf("terminal prior-generation history mutated capacity: %#v", events)
	}
	current, ok, err := ledger.Get(record.RunnerRequestID)
	if err != nil || !ok {
		t.Fatalf("terminal history disappeared: ok=%v err=%v", ok, err)
	}
	if current.ControllerPolicySHA256 != record.ControllerPolicySHA256 || current.State != "COMPLETED" {
		t.Fatalf("terminal history was rewritten: %#v", current)
	}
}

func TestControllerPolicyDigestDriftIsFatalBeforeMutation(t *testing.T) {
	events := []string{}
	ledger := newMemoryLedger()
	policy := testPolicy()
	job := verifiedJob{
		RunnerRequestID: 18,
		WorkflowRunID:   108,
		WorkflowPath:    ".github/workflows/control.yml",
		WorkflowBlobSHA: strings.Repeat("c", 40),
	}
	record, err := newJobRecord(policy, job, "ACQUIRED", time.Now())
	if err != nil {
		t.Fatal(err)
	}
	record.ControllerPolicySHA256 = strings.Repeat("e", 64)
	if err := ledger.Put(record); err != nil {
		t.Fatal(err)
	}
	scaler := testScaler(
		&fakeVerifier{trusted: true},
		ledger,
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)
	err = scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 1},
	})
	if err == nil || !strings.Contains(err.Error(), "controller-policy binding mismatch") {
		t.Fatalf("policy drift must be fatal, got %v", err)
	}
	if len(events) != 0 {
		t.Fatalf("policy drift mutated capacity: %#v", events)
	}
}

func TestReadSecretFileAllowsOnlyReadOnlyCredentialGroup(t *testing.T) {
	path := t.TempDir() + "/github-token"
	if err := os.WriteFile(path, []byte("token\n"), 0o640); err != nil {
		t.Fatal(err)
	}
	if _, err := readSecretFile(path); err != nil {
		t.Fatalf("0640 project credential must be readable: %v", err)
	}
	if err := os.Chmod(path, 0o660); err != nil {
		t.Fatal(err)
	}
	if _, err := readSecretFile(path); err == nil {
		t.Fatal("group-writable project credential must be rejected")
	}
}


func TestRESTDemandDiscoveryIsCoalescedWithinAntiSpamInterval(t *testing.T) {
	events := []string{}
	verifier := &fakeVerifier{discoverySafe: true}
	scaler := testScaler(
		verifier,
		newMemoryLedger(),
		&fakeSession{},
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)
	now := time.Date(2026, 11, 27, 12, 0, 0, 0, time.UTC)
	scaler.now = func() time.Time { return now }
	scaler.restDemandMinInterval = time.Minute

	msg := &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 0},
	}
	if err := scaler.Scale(context.Background(), msg); err != nil {
		t.Fatal(err)
	}
	if verifier.discoveryCalls != 1 {
		t.Fatalf("first REST demand discovery calls=%d want=1", verifier.discoveryCalls)
	}
	if len(events) != 0 {
		t.Fatalf("empty fresh REST evidence must not provision capacity: %#v", events)
	}

	for i := 0; i < 10; i++ {
		now = now.Add(5 * time.Second)
		if err := scaler.Scale(context.Background(), msg); err != nil {
			t.Fatal(err)
		}
	}
	if verifier.discoveryCalls != 1 {
		t.Fatalf("REST demand spam inside interval calls=%d want=1", verifier.discoveryCalls)
	}
	if len(events) != 0 {
		t.Fatalf("coalesced REST path used stale evidence to provision: %#v", events)
	}

	now = now.Add(11 * time.Second)
	if err := scaler.Scale(context.Background(), msg); err != nil {
		t.Fatal(err)
	}
	if verifier.discoveryCalls != 2 {
		t.Fatalf("REST demand did not refresh after interval calls=%d want=2", verifier.discoveryCalls)
	}
}

func TestRESTDemandCoalescingNeverBlocksBrokerJobAvailable(t *testing.T) {
	events := []string{}
	verifier := &fakeVerifier{trusted: true, discoverySafe: true}
	ledger := newMemoryLedger()
	session := &fakeSession{}
	scaler := testScaler(
		verifier,
		ledger,
		session,
		&fakeJIT{events: &events},
		newFakeRoot(&events),
	)
	now := time.Date(2026, 11, 27, 12, 0, 0, 0, time.UTC)
	scaler.now = func() time.Time { return now }
	scaler.restDemandMinInterval = time.Hour

	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics: &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 0},
	}); err != nil {
		t.Fatal(err)
	}
	if verifier.discoveryCalls != 1 {
		t.Fatalf("initial REST discovery calls=%d want=1", verifier.discoveryCalls)
	}

	now = now.Add(time.Second)
	if err := scaler.Scale(context.Background(), &scaleset.RunnerScaleSetMessage{
		Statistics:           &scaleset.RunnerScaleSetStatistic{TotalAssignedJobs: 0},
		JobAvailableMessages: []*scaleset.JobAvailable{available(77, 177)},
	}); err != nil {
		t.Fatal(err)
	}
	if len(session.acquireCalls) != 1 || len(session.acquireCalls[0]) != 1 || session.acquireCalls[0][0] != 77 {
		t.Fatalf("broker JobAvailable was blocked by REST coalescing: %#v", session.acquireCalls)
	}
	if verifier.discoveryCalls != 1 {
		t.Fatalf("coalesced fallback unexpectedly re-hit REST calls=%d want=1", verifier.discoveryCalls)
	}
}
