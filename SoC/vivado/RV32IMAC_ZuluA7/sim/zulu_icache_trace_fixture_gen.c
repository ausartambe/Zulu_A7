#define TEST_TRACE_FORMAT_FILTER
#define main trace_prefilter_test_main
#include "trace_eval_prefilter_test.c"
#undef main

static void emit_string(const char *text)
{
	const unsigned char *p = (const unsigned char *)text;

	putchar('"');
	for (; *p; p++)
		printf("\\x%02x", *p);
	putchar('"');
}

int main(int argc, char **argv)
{
	const Elf32_Ehdr *header;
	struct trace_event_call reference;
	unsigned int selected[3] = {0}, total = 0, event_index;
	uint32_t start, end, maps_end, event, system, hash = 2166136261U;
	u32 filter[TRACE_FORMAT_FILTER_WORDS];
	FILE *f;
	long size;

	if (argc != 6)
		fail("Expected vmlinux, three table addresses and event index");
	start = strtoul(argv[2], NULL, 16);
	end = strtoul(argv[3], NULL, 16);
	maps_end = strtoul(argv[4], NULL, 16);
	event_index = strtoul(argv[5], NULL, 10);
	f = fopen(argv[1], "rb");
	if (!f || fseek(f, 0, SEEK_END) || (size = ftell(f)) <= 0 ||
	    fseek(f, 0, SEEK_SET))
		fail("Cannot open kernel ELF");
	image_size = size;
	image = malloc(image_size);
	if (!image || fread(image, 1, image_size, f) != image_size || fclose(f))
		fail("Cannot read kernel ELF");
	header = (const Elf32_Ehdr *)image;
	if (image_size < sizeof(*header) ||
	    memcmp(header->e_ident, ELFMAG, SELFMAG) ||
	    header->e_ident[EI_CLASS] != ELFCLASS32 ||
	    header->e_ident[EI_DATA] != ELFDATA2LSB ||
	    header->e_machine != EM_RISCV ||
	    header->e_phentsize != sizeof(Elf32_Phdr) ||
	    (uint64_t)header->e_phoff +
		(uint64_t)header->e_phnum * sizeof(Elf32_Phdr) > image_size ||
	    start > end || end > maps_end || ((end - start) | (maps_end - end)) & 3 ||
	    event_index >= (end - start) / 4)
		fail("Invalid ELF or event table");
	segments = (const Elf32_Phdr *)(image + header->e_phoff);
	segment_count = header->e_phnum;
	event = word(start + event_index * 4);
	system = word(word(event + 8));
	if (strcmp(string_at(system), "nfs4"))
		fail("Expected selected event to belong to nfs4");
	reference.print_fmt = strdup(string_at(word(event + 32)));
	if (!reference.print_fmt)
		fail("Out of memory");
	trace_format_filter_init(filter, reference.print_fmt);
	printf("static char fixture_format[] = ");
	emit_string(reference.print_fmt);
	printf(";\nstatic struct trace_eval_map fixture_maps[] = {\n");
	for (uint32_t m = end; m < maps_end; m += 4) {
		uint32_t entry = word(m);
		struct trace_eval_map map;
		bool matches;
		int category;

		if (word(entry) != system)
			continue;
		map.eval_string = string_at(word(entry + 4));
		map.eval_value = (unsigned long)(long)(int32_t)word(entry + 8);
		matches = trace_format_filter_may_match(filter, map.eval_string);
		category = !matches ? 0 :
			strstr(reference.print_fmt, map.eval_string) ? 1 : 2;
		if (selected[category] >= 3)
			continue;
		selected[category]++;
		total++;
		printf("    { ");
		emit_string(map.eval_string);
		printf(", 0x%08xUL },\n", word(entry + 8));
		if (matches)
			update_event_printk(&reference, &map);
	}
	printf("};\n");
	if (selected[0] != 3 || selected[1] != 3 || selected[2] != 3 || total != 9)
		fail("Insufficient mixed fixture maps");
	for (const unsigned char *p = (unsigned char *)reference.print_fmt; *p; p++)
		hash = (hash ^ *p) * 16777619U;
	printf("#define FIXTURE_EXPECTED_HASH 0x%08xU\n", hash);
	printf("#define FIXTURE_EXPECTED_WARNINGS %uU\n", warnings);
	fprintf(stderr, "Fixture: nfs4 event %u, %u skipped, %u present, %u passed but absent\n",
		event_index, selected[0], selected[1], selected[2]);
	free(reference.print_fmt);
	free(image);
	return 0;
}
