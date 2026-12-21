#include <ctype.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint32_t u32;
typedef uint64_t u64;

struct event_class { const char *system; };
struct trace_event_call { struct event_class *class; int id; char *print_fmt; };
struct trace_eval_map { const char *system; int id; const char *eval_string; };

static int ftrace_events, trace_event_sem, event_count;
static struct trace_event_call *test_calls;
static unsigned long riscv_timebase = 1000000;
static u64 ticks;
static char formats[1024], fields[1024], diagnostics[2048];
static size_t format_length, field_length, diagnostic_length;

#define list_for_each_entry_safe(pos, tmp, head, member) \
	for (int index = ((void)(head), 0); \
	     index < event_count && ((pos) = &test_calls[index], (tmp) = NULL, (void)(tmp), 1); \
	     index++)

static void down_write(int *sem) { (void)sem; }
static void up_write(int *sem) { (void)sem; }
static void cond_resched(void) { }
static u64 get_cycles64(void) { ticks += 3; return ticks; }

static void record(char *output, size_t *length, struct trace_event_call *call,
		   struct trace_eval_map *map)
{
	int n = snprintf(output + *length, 1024 - *length, "%d:%d ",
			 call->id, map ? map->id : -1);

	if (n < 0 || (size_t)n >= 1024 - *length)
		exit(1);
	*length += n;
}

static void update_event_printk(struct trace_event_call *call,
				struct trace_eval_map *map)
{
	record(formats, &format_length, call, map);
}

static void update_event_fields(struct trace_event_call *call,
				struct trace_eval_map *map)
{
	record(fields, &field_length, call, map);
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

#include "trace_format_filter.inc"
#include "trace_format_reference.inc"
#include "trace_format_candidate.inc"

static void reset_observations(void)
{
	format_length = field_length = diagnostic_length = 0;
	formats[0] = fields[0] = diagnostics[0] = '\0';
	ticks = 0;
}

static void check_case(struct trace_eval_map **maps, int len, bool profile,
		       const char *expected_formats)
{
	char original_formats[sizeof(formats)], original_fields[sizeof(fields)];
	char original_diagnostics[sizeof(diagnostics)];

	reset_observations();
	trace_event_update_reference(maps, len, profile);
	strcpy(original_formats, formats);
	strcpy(original_fields, fields);
	strcpy(original_diagnostics, diagnostics);

	reset_observations();
	trace_event_update_all(maps, len, profile);
	if (strcmp(original_fields, fields) ||
	    strcmp(original_diagnostics, diagnostics) ||
	    strcmp(expected_formats ? expected_formats : original_formats, formats)) {
		fprintf(stderr, "Event-update mismatch:\nformats=%s\nfields=%s\ndiag=%s\n",
			formats, fields, diagnostics);
		exit(1);
	}
}

int main(void)
{
	static const char a[] = "a", b[] = "b", c[] = "c", other_a[] = "a";
	struct event_class classes[] = { { a }, { b }, { c } };
	struct trace_event_call calls[] = {
		{ &classes[0], 0, "PRESENT + VAL;" },
		{ &classes[1], 1, "OTHER;" },
		{ &classes[0], 2, "ABSENT + X;" },
		{ &classes[2], 3, "NONE;" }
	};
	struct trace_eval_map entries[] = {
		{ a, 0, "PRESENT" }, { b, 1, "MISSING" },
		{ a, 2, "ABSENT" }, { other_a, 3, "PRESENT" },
		{ a, 4, "X" }
	};
	struct trace_eval_map *maps[] = {
		&entries[0], &entries[1], &entries[2], &entries[3], &entries[4]
	};

	test_calls = calls;
	event_count = sizeof(calls) / sizeof(calls[0]);
	check_case(maps, 5, false, NULL);
	check_case(maps, 5, true, "0:0 0:4 2:2 2:4 ");
	check_case(NULL, 0, false, NULL);
	check_case(NULL, 0, true, "");
#ifdef TEST_TRACE_ALL_WINDOWS
	{
		struct trace_eval_map longer = { a, 5, "PRES_MISSING" };
		struct trace_eval_map *longer_maps[] = { &longer };

		check_case(longer_maps, 1, false, NULL);
		check_case(longer_maps, 1, true, "");
	}
#endif
	puts("PASS: module path, field order, pointer identity and unmatched events");
	return 0;
}
