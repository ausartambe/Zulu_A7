#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint64_t u64;

struct event_class { const char *system; };
struct trace_event_call { struct event_class *class; int id; };
struct trace_eval_map { const char *system; int id; };

static int ftrace_events, trace_event_sem;
static struct trace_event_call *test_calls;
static int event_count;
static unsigned long riscv_timebase = 1000000;
static u64 ticks;
static char operations[1024], diagnostics[2048];
static size_t operation_length, diagnostic_length;

#define list_for_each_entry_safe(pos, tmp, head, member) \
	for (int index = ((void)(head), 0); \
	     index < event_count && ((pos) = &test_calls[index], (tmp) = NULL, (void)(tmp), 1); \
	     index++)

static void down_write(int *sem) { (void)sem; }
static void up_write(int *sem) { (void)sem; }
static void cond_resched(void) { }
static u64 get_cycles64(void) { ticks += 3; return ticks; }

static void record(char kind, struct trace_event_call *call,
		   struct trace_eval_map *map)
{
	int n = snprintf(operations + operation_length,
			 sizeof(operations) - operation_length, "%c%d:%d ",
			 kind, call->id, map ? map->id : -1);
	if (n < 0 || (size_t)n >= sizeof(operations) - operation_length)
		exit(1);
	operation_length += n;
}

static void update_event_printk(struct trace_event_call *call,
				struct trace_eval_map *map)
{
	record('p', call, map);
}

static void update_event_fields(struct trace_event_call *call,
				struct trace_eval_map *map)
{
	record('f', call, map);
}

static void pr_info(const char *format, ...)
{
	va_list args;
	int n;

	va_start(args, format);
	n = vsnprintf(diagnostics + diagnostic_length,
		      sizeof(diagnostics) - diagnostic_length, format, args);
	va_end(args);
	if (n < 0 || (size_t)n >= sizeof(diagnostics) - diagnostic_length)
		exit(1);
	diagnostic_length += n;
}

#include "trace_detail_reference.inc"
#include "trace_detail_instrumented.inc"

static void reset_observations(void)
{
	operation_length = diagnostic_length = 0;
	operations[0] = diagnostics[0] = '\0';
	ticks = 0;
}

static void check_case(struct trace_eval_map **maps, int len,
		       const char *expected_counts, const char *expected_times)
{
	char reference[sizeof(operations)];

	reset_observations();
	trace_event_update_reference(maps, len);
	strcpy(reference, operations);

	reset_observations();
	trace_event_update_all(maps, len, false);
	if (strcmp(reference, operations) || diagnostic_length || ticks) {
		fprintf(stderr, "Module-path behavior changed\n");
		exit(1);
	}

	reset_observations();
	trace_event_update_all(maps, len, true);
	if (strcmp(reference, operations) ||
	    !strstr(diagnostics, expected_counts) ||
	    !strstr(diagnostics, expected_times) ||
	    !strstr(diagnostics, "calibration_pairs=1024 ticks=3072")) {
		fprintf(stderr, "Built-in profiling mismatch:\n%s\n%s\n",
			operations, diagnostics);
		exit(1);
	}
}

int main(void)
{
	static const char a[] = "a", b[] = "b", c[] = "c", other_a[] = "a";
	struct event_class classes[] = { { a }, { b }, { c } };
	struct trace_event_call calls[] = {
		{ &classes[0], 0 }, { &classes[0], 1 },
		{ &classes[1], 2 }, { &classes[1], 3 }, { &classes[2], 4 }
	};
	struct trace_eval_map entries[] = {
		{ a, 0 }, { a, 1 }, { b, 2 }, { other_a, 3 }
	};
	struct trace_eval_map *maps[] = {
		&entries[0], &entries[1], &entries[2], &entries[3]
	};

	test_calls = calls;
	event_count = sizeof(calls) / sizeof(calls[0]);
	check_case(maps, 4, "events=5 comparisons=18 matches=6 unmatched=1",
		   "format_ticks=18 field_ticks=18 sanitize_ticks=3");
	check_case(NULL, 0, "events=5 comparisons=0 matches=0 unmatched=5",
		   "format_ticks=0 field_ticks=0 sanitize_ticks=15");
	puts("PASS: trace profiling preserves operation order and module behavior");
	return 0;
}
