#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef uint32_t u32;
struct trace_eval_map { const char *eval_string; unsigned long eval_value; };
struct trace_event_call { char *print_fmt; };
static unsigned int warnings;

#define isdigit(c) ((unsigned int)((unsigned char)(c) - '0') < 10)
#define isalpha(c) ((unsigned int)(((unsigned char)(c) | 32U) - 'a') < 26)
#define isalnum(c) (isalpha(c) || isdigit(c))
#define WARN_ON_ONCE(c) ((c) ? (++warnings, 1) : 0)

static size_t strlen(const char *p)
{
	const char *start = p;

	while (*p)
		p++;
	return p - start;
}

static void *memset(void *dst, int value, size_t count)
{
	unsigned char *p = dst;

	for (size_t i = 0; i < count; i++)
		p[i] = value;
	return dst;
}

static void *memmove(void *dst, const void *src, size_t count)
{
	unsigned char *d = dst;
	const unsigned char *s = src;

	if (d < s)
		for (size_t i = 0; i < count; i++)
			d[i] = s[i];
	else
		while (count--)
			d[count] = s[count];
	return dst;
}

static char *strchr(const char *p, int c)
{
	for (; *p != (char)c; p++)
		if (!*p)
			return NULL;
	return (char *)p;
}

static int strncmp(const char *a, const char *b, size_t count)
{
	for (size_t i = 0; i < count; i++) {
		unsigned char x = a[i], y = b[i];

		if (x != y)
			return x - y;
		if (!x)
			return 0;
	}
	return 0;
}

static int decimal_format(char *dst, size_t size, const char *fmt, long value)
{
	unsigned long number = value < 0 ? 0UL - (unsigned long)value : (unsigned long)value;
	char digits[12];
	unsigned int n = 0, length, offset = 0;

	(void)fmt;
	do {
		digits[n++] = '0' + number % 10;
		number /= 10;
	} while (number);
	length = n + (value < 0);
	if (size) {
		if (value < 0 && offset + 1 < size)
			dst[offset++] = '-';
		while (n && offset + 1 < size)
			dst[offset++] = digits[--n];
		dst[offset] = 0;
	}
	return length;
}

#define snprintf decimal_format
#include "cache_kernel_helpers.inc"
#include "cache_fixture_data.inc"

int main(void)
{
	volatile uint32_t *signal = (volatile uint32_t *)0xf0000000U;
	struct trace_event_call call = { fixture_format };
	u32 filter[TRACE_FORMAT_FILTER_WORDS], hash = 2166136261U;

	*signal = 1;
	trace_format_filter_init(filter, call.print_fmt);
	for (size_t i = 0; i < sizeof(fixture_maps) / sizeof(fixture_maps[0]); i++)
		if (trace_format_filter_may_match(filter, fixture_maps[i].eval_string))
			update_event_printk(&call, &fixture_maps[i]);
	*signal = 2;
	for (const unsigned char *p = (unsigned char *)call.print_fmt; *p; p++)
		hash = (hash ^ *p) * 16777619U;
	*signal = hash == FIXTURE_EXPECTED_HASH &&
		  warnings == FIXTURE_EXPECTED_WARNINGS ? 3 : 7;
	for (;;)
		;
}
