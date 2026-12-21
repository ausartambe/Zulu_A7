#include <ctype.h>
#include <elf.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct trace_eval_map {
	const char *eval_string;
	unsigned long eval_value;
};

struct trace_event_call {
	char *print_fmt;
};

static unsigned long long classifications;
static unsigned long long search_bytes;
static unsigned int warnings;

static int counted_isdigit(unsigned char c)
{
	classifications++;
	return isdigit(c);
}

static int counted_isalpha(unsigned char c)
{
	classifications++;
	return isalpha(c);
}

static int counted_isalnum(unsigned char c)
{
	classifications++;
	return isalnum(c);
}

static char *counted_strchr(const char *s, int c)
{
	do {
		search_bytes++;
		if (*s == c)
			return (char *)s;
	} while (*s++);
	return NULL;
}

#undef isdigit
#undef isalpha
#undef isalnum
#define isdigit(c) counted_isdigit(c)
#define isalpha(c) counted_isalpha(c)
#define isalnum(c) counted_isalnum(c)
#define WARN_ON_ONCE(c) ((c) ? (++warnings, 1) : 0)
#define eval_replace baseline_eval_replace
#define update_event_printk baseline_update_event_printk
#include "baseline.inc"
#undef eval_replace
#undef update_event_printk
#define strchr counted_strchr
#include "patched.inc"
#undef strchr

#ifdef TEST_TRACE_FORMAT_FILTER
typedef uint32_t u32;
#include "trace_format_filter.inc"

static u32 format_filter[TRACE_FORMAT_FILTER_WORDS];
static struct trace_event_call filtered;
static unsigned long long filter_skips;

static void filter_begin(const char *format)
{
	filtered.print_fmt = strdup(format);
	if (!filtered.print_fmt) {
		fprintf(stderr, "Out of memory\n");
		exit(1);
	}
	trace_format_filter_init(format_filter, format);
}
#endif

static unsigned char *image;
static size_t image_size;
static const Elf32_Phdr *segments;
static unsigned int segment_count;
static unsigned long long baseline_checks, patched_checks, pairs;

static void fail(const char *message)
{
	fprintf(stderr, "%s\n", message);
	exit(1);
}

static const unsigned char *address(uint32_t va, size_t length)
{
	unsigned int i;

	for (i = 0; i < segment_count; i++) {
		const Elf32_Phdr *p = &segments[i];
		uint64_t offset;

		if (p->p_type != PT_LOAD || va < p->p_vaddr)
			continue;
		offset = (uint64_t)va - p->p_vaddr;
		if (offset + length > p->p_filesz ||
		    (uint64_t)p->p_offset + offset + length > image_size)
			continue;
		return image + p->p_offset + offset;
	}
	fail("ELF address is not file-backed");
	return NULL;
}

static uint32_t word(uint32_t va)
{
	const unsigned char *p = address(va, 4);

	return (uint32_t)p[0] | (uint32_t)p[1] << 8 |
	       (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}

static const char *string_at(uint32_t va)
{
	unsigned int i;

	for (i = 0; i < segment_count; i++) {
		const Elf32_Phdr *p = &segments[i];
		uint64_t offset;
		const char *s;
		size_t available;

		if (p->p_type != PT_LOAD || va < p->p_vaddr)
			continue;
		offset = (uint64_t)va - p->p_vaddr;
		if (offset >= p->p_filesz ||
		    (uint64_t)p->p_offset + p->p_filesz > image_size)
			continue;
		s = (const char *)image + p->p_offset + offset;
		available = p->p_filesz - (size_t)offset;
		if (!memchr(s, 0, available))
			fail("Unterminated ELF string");
		return s;
	}
	fail("ELF string is not file-backed");
	return NULL;
}

static void compare(struct trace_event_call *before, struct trace_event_call *after,
		    struct trace_eval_map *map)
{
	unsigned int original_warnings;

	classifications = 0;
	warnings = 0;
	baseline_update_event_printk(before, map);
	baseline_checks += classifications;
	original_warnings = warnings;
	classifications = 0;
	warnings = 0;
	update_event_printk(after, map);
	patched_checks += classifications;
	if (warnings != original_warnings || strcmp(before->print_fmt, after->print_fmt)) {
		fprintf(stderr, "Mismatch for map '%s'\n", map->eval_string);
		exit(1);
	}
#ifdef TEST_TRACE_FORMAT_FILTER
	{
		unsigned long long original_search = search_bytes;

		warnings = 0;
		if (trace_format_filter_may_match(format_filter, map->eval_string)) {
			update_event_printk(&filtered, map);
		} else {
			if (strstr(filtered.print_fmt, map->eval_string))
				fail("Format filter skipped a present substring");
			filter_skips++;
		}
		if (warnings != original_warnings ||
		    strcmp(before->print_fmt, filtered.print_fmt)) {
			fprintf(stderr, "Format-filter mismatch for map '%s'\n",
				map->eval_string);
			exit(1);
		}
		search_bytes = original_search;
	}
#endif
	pairs++;
}

static void synthetic_tests(void)
{
	static const char *formats[] = {
		"", "ABC ABCD _ABC ABC_", "\"ABC\" ABC",
		"REC->ABC + ABC + 1ABC + ABC.DEF",
		"\\ABC ABC \\\\\"ABC\" ABC", "A AB ABC",
		"ABC + DEF + ABC", "AA + A1 + A", "\"unterminated ABC",
		"FOOBAR + RIGHT;", "FOOBAR_BAZ + -123;"
	};
	static const char *names[] = {"ABC", "A", "AB", "DEF", "ABC", "_ABC",
				      "ABC_", "MISSING", "", "AA", "A1",
				      "FOOBAR", "RIGHT", "-123", "123", "FOOBAR_BAZ"};
	size_t i, j;

	for (i = 0; i < sizeof(formats) / sizeof(formats[0]); i++) {
		struct trace_event_call before = {strdup(formats[i])};
		struct trace_event_call after = {strdup(formats[i])};

		if (!before.print_fmt || !after.print_fmt)
			fail("Out of memory");
#ifdef TEST_TRACE_FORMAT_FILTER
		filter_begin(formats[i]);
#endif
		for (j = 0; j < sizeof(names) / sizeof(names[0]); j++) {
			struct trace_eval_map map = {names[j], (unsigned long)(long)-123};

			compare(&before, &after, &map);
		}
		free(before.print_fmt);
		free(after.print_fmt);
#ifdef TEST_TRACE_FORMAT_FILTER
		free(filtered.print_fmt);
#endif
	}
}

static void kernel_tests(const char *filename, uint32_t events_start,
			 uint32_t events_end, uint32_t maps_end)
{
	FILE *f = fopen(filename, "rb");
	const Elf32_Ehdr *header;
	long size;
	uint32_t e, m;
	unsigned int event_count = 0;

	if (!f || fseek(f, 0, SEEK_END) || (size = ftell(f)) <= 0 ||
	    fseek(f, 0, SEEK_SET))
		fail("Cannot open kernel ELF");
	image_size = (size_t)size;
	image = malloc(image_size);
	if (!image || fread(image, 1, image_size, f) != image_size || fclose(f))
		fail("Cannot read kernel ELF");
	if (image_size < sizeof(*header))
		fail("Truncated ELF");
	header = (const Elf32_Ehdr *)image;
	if (memcmp(header->e_ident, ELFMAG, SELFMAG) ||
	    header->e_ident[EI_CLASS] != ELFCLASS32 ||
	    header->e_ident[EI_DATA] != ELFDATA2LSB ||
	    header->e_machine != EM_RISCV ||
	    header->e_phentsize != sizeof(Elf32_Phdr) ||
	    (uint64_t)header->e_phoff + (uint64_t)header->e_phnum * sizeof(Elf32_Phdr) > image_size ||
	    events_start > events_end || events_end > maps_end ||
	    ((events_end - events_start) | (maps_end - events_end)) & 3)
		fail("Unexpected kernel ELF or table bounds");
	segments = (const Elf32_Phdr *)(image + header->e_phoff);
	segment_count = header->e_phnum;

	for (e = events_start; e < events_end; e += 4) {
		uint32_t event = word(e);
		uint32_t system = word(word(event + 8));
		const char *fmt = string_at(word(event + 32));
		struct trace_event_call before = {strdup(fmt)};
		struct trace_event_call after = {strdup(fmt)};

		if (!before.print_fmt || !after.print_fmt)
			fail("Out of memory");
#ifdef TEST_TRACE_FORMAT_FILTER
		filter_begin(fmt);
#endif
		for (m = events_end; m < maps_end; m += 4) {
			uint32_t entry = word(m);
			struct trace_eval_map map;

			if (word(entry) != system)
				continue;
			map.eval_string = string_at(word(entry + 4));
			map.eval_value = (unsigned long)(long)(int32_t)word(entry + 8);
			compare(&before, &after, &map);
		}
		event_count++;
		free(before.print_fmt);
		free(after.print_fmt);
#ifdef TEST_TRACE_FORMAT_FILTER
		free(filtered.print_fmt);
#endif
	}
	printf("Compared %u built-in events and %llu total map applications.\n",
	       event_count, pairs);
	printf("Parser character classifications: baseline %llu, patched %llu; "
	       "prefilter bytes inspected: %llu.\n",
	       baseline_checks, patched_checks, search_bytes);
	free(image);
}

#ifdef TEST_TRACE_FORMAT_FILTER
static uint32_t random_state = 123456789;

static uint32_t next_random(void)
{
	random_state ^= random_state << 13;
	random_state ^= random_state >> 17;
	random_state ^= random_state << 5;
	return random_state;
}

static void filter_edge_tests(void)
{
	u32 filter[TRACE_FORMAT_FILTER_WORDS];
	unsigned int hash;
	char candidate[5] = "AAAA";
	bool collision = false;

	trace_format_filter_init(filter, "AAAA;");
	if (!trace_format_filter_may_match(filter, "") ||
	    !trace_format_filter_may_match(filter, "A") ||
	    !trace_format_filter_may_match(filter, "-123") ||
	    trace_format_filter_may_match(filter, "ZZZZ"))
		fail("Short, numeric or absent filter case failed");

	hash = trace_format_hash((const unsigned char *)"AAAA");
	for (unsigned int i = 1; i < 26U * 26 * 26 * 26; i++) {
		unsigned int n = i;

		for (int j = 0; j < 4; j++) {
			candidate[j] = 'A' + n % 26;
			n /= 26;
		}
		if (trace_format_hash((const unsigned char *)candidate) == hash) {
			collision = true;
			break;
		}
	}
	if (!collision || !trace_format_filter_may_match(filter, candidate))
		fail("Hash collision incorrectly rejected");
}

static void randomized_tests(void)
{
	static const char alphabet[] = "ABCDEFabcdef0123456789_-.+>\\\" ()";
	unsigned long long skips_before = filter_skips;

	for (unsigned int i = 0; i < 10000; i++) {
		char text[202], name[17];
		unsigned int length = next_random() % 200;
		struct trace_event_call before, after;

		for (unsigned int j = 0; j < length; j++)
			text[j] = alphabet[next_random() % (sizeof(alphabet) - 1)];
		text[length++] = ';';
		text[length] = '\0';
		before.print_fmt = strdup(text);
		after.print_fmt = strdup(text);
		if (!before.print_fmt || !after.print_fmt)
			fail("Out of memory");
		filter_begin(text);
		for (unsigned int j = 0; j < 16; j++) {
			size_t current = strlen(before.print_fmt) - 1;
			unsigned int name_len = next_random() % 17;
			struct trace_eval_map map;

			if (current && (next_random() & 1)) {
				size_t pos = next_random() % current;

				if (name_len > current - pos)
					name_len = current - pos;
				memcpy(name, before.print_fmt + pos, name_len);
			} else {
				for (unsigned int k = 0; k < name_len; k++)
					name[k] = alphabet[next_random() % (sizeof(alphabet) - 1)];
			}
			name[name_len] = '\0';
			map.eval_string = name;
			map.eval_value = (unsigned long)(long)(int32_t)next_random();
			compare(&before, &after, &map);
		}
		free(before.print_fmt);
		free(after.print_fmt);
		free(filtered.print_fmt);
	}
	printf("Randomized differential test: 160000 sequential maps, %llu skips.\n",
	       filter_skips - skips_before);
}
#endif

int main(int argc, char **argv)
{
	char *end;
	unsigned long bounds[3];
	int i;

	if (argc != 5)
		fail("Usage: test vmlinux event_start event_end map_end");
	for (i = 0; i < 3; i++) {
		bounds[i] = strtoul(argv[i + 2], &end, 16);
		if (*end || bounds[i] > UINT32_MAX)
			fail("Invalid table bound");
	}
	synthetic_tests();
	kernel_tests(argv[1], bounds[0], bounds[1], bounds[2]);
#ifdef TEST_TRACE_FORMAT_FILTER
	filter_edge_tests();
	randomized_tests();
#endif
	puts("Trace-format differential tests passed.");
	return 0;
}
