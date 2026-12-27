typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#ifdef SPARSE_LINUX_BOOT
#include "sparse_image.h"
#if !defined(LINUX_BOOT) || !defined(FAST_SD_SPI)
#error SPARSE_LINUX_BOOT requires the fast Linux loader
#endif
#endif

#define GPIO       (*(volatile u32 *)0xf0000000u)
#define SPI_CS     (*(volatile u8  *)0xf0000100u)
#define SPI_DATA   (*(volatile u8  *)0xf0000104u)
#define SPI_STATUS (*(volatile u32 *)0xf0000108u)
#define SECTOR     ((volatile u8 *)0x00013000u)

#ifdef FAST_SD_SPI
#ifndef LINUX_BOOT
#error FAST_SD_SPI requires LINUX_BOOT
#endif
#define SPI_FAST_MODE (*(volatile u32 *)0xf000010cu)
#endif

#ifdef LINUX_BOOT
#define UART_DATA   (*(volatile u8  *)0xf0000200u)
#define UART_STATUS (*(volatile u32 *)0xf0000204u)

static void uart_wait(void) {
    while (UART_STATUS & 2u) { }
}

static void uart_char(char value) {
    uart_wait();
    UART_DATA = (u8)value;
}

static void uart_text(const char *text) {
    while (*text) uart_char(*text++);
}

static void progress(const char *name, u32 filled) {
    u32 percent = filled * 5u;
    uart_text("\rLoading ");
    uart_text(name);
    uart_text(" [");
    for (u32 i = 0; i < 20; ++i) uart_char(i < filled ? '#' : ' ');
    uart_text("] ");
    uart_char(percent >= 100 ? '1' : ' ');
    uart_char(percent >= 10 ? (char)('0' + (percent / 10u) % 10u) : ' ');
    uart_char((char)('0' + percent % 10u));
    uart_char('%');
}
#endif

static u16 le16(volatile u8 *p) { return (u16)p[0] | ((u16)p[1] << 8); }
static u32 le32(volatile u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }

static void fail(u32 color) {
    GPIO = color;
#ifdef LINUX_BOOT
    uart_text("\r\nBoot error ");
    uart_char((char)('0' + color));
    switch (color) {
        case 1: uart_text(": SD CMD0 failed or application returned"); break;
        case 2: uart_text(": SD CMD8 failed or file truncated"); break;
        case 3: uart_text(": SD sector command failed"); break;
        case 4: uart_text(": SDHC initialization failed"); break;
        case 5: uart_text(": SPI or SD data timeout"); break;
        case 6: uart_text(": invalid FAT32 volume or boot file"); break;
#ifdef SPARSE_LINUX_BOOT
        case 7: uart_text(": invalid or corrupt sparse Linux image"); break;
#endif
    }
    uart_text("\r\n");
    uart_wait();
#endif
    for (;;) { }
}

static u8 spi(u8 value) {
    SPI_DATA = value;
    u32 retries = 1000000;
    while (SPI_STATUS & 1u) {
        if (--retries == 0) fail(5);
    }
    return SPI_DATA;
}

static void select_card(u8 selected) { SPI_CS = selected ? 0u : 1u; spi(0xff); }

static u8 command(u8 number, u32 argument, u8 crc) {
    u8 response;
    spi((u8)(0x40u | number));
    spi((u8)(argument >> 24));
    spi((u8)(argument >> 16));
    spi((u8)(argument >> 8));
    spi((u8)argument);
    spi(crc);
    for (u32 retry = 0; retry != 16; ++retry) {
        response = spi(0xff);
        if ((response & 0x80u) == 0) return response;
    }
    return 0xff;
}

static u8 acmd41(void) {
    select_card(1); command(55, 0, 0x01); select_card(0);
    select_card(1); u8 response = command(41, 0x40000000u, 0x01); select_card(0);
    return response;
}

static void sd_init(void) {
    u8 r7[4], ocr[4];
    select_card(0);
    for (u32 count = 0; count != 10; ++count) spi(0xff);
    select_card(1); u8 response = command(0, 0, 0x95); select_card(0);
    if (response != 1) fail(1);                 /* red: CMD0 timeout/response */
    select_card(1); response = command(8, 0x1aau, 0x87);
    for (u32 count = 0; count != 4; ++count) r7[count] = spi(0xff);
    select_card(0);
    if (response != 1 || r7[2] != 1 || r7[3] != 0xaa) fail(2);
    for (u32 retry = 0; retry != 4096; ++retry) {
        if (acmd41() == 0) {
            select_card(1); response = command(58, 0, 0x01);
            for (u32 count = 0; count != 4; ++count) ocr[count] = spi(0xff);
            select_card(0);
            if (response != 0 || (ocr[0] & 0xc0u) != 0xc0u) fail(4);
            return;
        }
    }
    fail(4);
}

static void read_sector(u32 lba) {
    select_card(1);
    if (command(17, lba, 0x01) != 0) fail(3);  /* red + green: CMD17 response */
    for (u32 retry = 0; retry != 65536; ++retry) if (spi(0xff) == 0xfe) {
        for (u32 index = 0; index != 512; ++index) SECTOR[index] = spi(0xff);
        spi(0xff); spi(0xff);
        select_card(0);
        return;
    }
    fail(5);                                    /* red + blue: data token timeout */
}

static u32 multiply(u32 left, u32 right) {
    u32 result = 0;
    while (right) { if (right & 1u) result += left; left <<= 1; right >>= 1; }
    return result;
}

static u32 next_cluster(u32 cluster, u32 fat_lba) {
    u32 offset = cluster << 2;
    read_sector(fat_lba + (offset >> 9));
    return le32(SECTOR + (offset & 511u)) & 0x0fffffffu;
}

#ifdef SPARSE_LINUX_BOOT
struct sparse_stream {
    u32 cluster, sector, sectors_per_cluster, first_data, fat_lba;
};

static int sparse_next_sector(void *context) {
    struct sparse_stream *stream = context;
    if (stream->sector == stream->sectors_per_cluster) {
        stream->cluster = next_cluster(stream->cluster, stream->fat_lba);
        stream->sector = 0;
    }
    if (stream->cluster < 2 || stream->cluster >= 0x0ffffff8u) return 0;
    u32 cluster_lba = stream->first_data +
                      multiply(stream->cluster - 2, stream->sectors_per_cluster);
    read_sector(cluster_lba + stream->sector);
    ++stream->sector;
    return 1;
}

static void sparse_progress(u32 loaded, u32 total) {
    static u32 displayed;
    u32 filled = (loaded * 20u) / total;
    if (!loaded) {
        displayed = 0;
        progress("LINUXSP.BIN", 0);
    } else {
        if (filled > 19) filled = 19;
        if (filled > displayed) {
            displayed = filled;
            progress("LINUXSP.BIN", displayed);
        }
    }
}
#endif

static int find_file(const char *name, u32 root_cluster, u32 sectors_per_cluster,
                     u32 first_data, u32 fat_lba, u32 *file_cluster, u32 *file_size) {
    u32 cluster = root_cluster;
    while (cluster >= 2 && cluster < 0x0ffffff8u) {
        u32 cluster_lba = first_data + multiply(cluster - 2, sectors_per_cluster);
        for (u32 sector = 0; sector != sectors_per_cluster; ++sector) {
            read_sector(cluster_lba + sector);
            for (u32 entry = 0; entry != 512; entry += 32) {
                volatile u8 *directory = SECTOR + entry;
                if (directory[0] == 0) return 0;
                if (directory[0] == 0xe5 || (directory[11] & 0x18u)) continue;
                u32 index = 0;
                while (index != 11 && directory[index] == (u8)name[index]) ++index;
                if (index == 11) {
                    *file_cluster = ((u32)le16(directory + 20) << 16) | le16(directory + 26);
                    *file_size = le32(directory + 28);
                    return 1;
                }
            }
        }
        cluster = next_cluster(cluster, fat_lba);
    }
    return 0;
}

void boot_main(void) {
    u32 volume_lba = 0, reserved, fats, fat_sectors, first_data, root_cluster, sectors_per_cluster;
    u32 cluster, file_cluster = 0, file_size = 0;
    u32 load_address = 0x00004000u, max_size = 0x7000u;
    int found;
#ifdef SPARSE_LINUX_BOOT
    int sparse = 0;
#endif
#ifdef LINUX_BOOT
    uart_text("\r\nZulu boot: initializing microSD...\r\n");
#endif
    sd_init();
#ifdef FAST_SD_SPI
    SPI_FAST_MODE = 1u;
    uart_text("microSD: fast SPI enabled.\r\n");
#endif
#ifdef LINUX_BOOT
    uart_text("Reading FAT32 volume...\r\n");
#endif
    read_sector(0);
    if (le16(SECTOR + 510) != 0xaa55u) fail(6); /* green + blue: invalid boot sector or MBR */
    if (le16(SECTOR + 11) != 512u) {
        if ((SECTOR[446 + 4] != 0x0bu && SECTOR[446 + 4] != 0x0cu) || !le32(SECTOR + 446 + 8)) fail(6);
        volume_lba = le32(SECTOR + 446 + 8);
        read_sector(volume_lba);
        if (le16(SECTOR + 510) != 0xaa55u || le16(SECTOR + 11) != 512u) fail(6);
    }
    sectors_per_cluster = SECTOR[13];
    reserved = le16(SECTOR + 14);
    fats = SECTOR[16];
    fat_sectors = le32(SECTOR + 36);
    root_cluster = le32(SECTOR + 44);
    if (!sectors_per_cluster || !fat_sectors || root_cluster < 2) fail(6);
    first_data = volume_lba + reserved + multiply(fats, fat_sectors);

#ifdef LINUX_BOOT
#ifdef SPARSE_LINUX_BOOT
    found = find_file("LINUXSP BIN", root_cluster, sectors_per_cluster, first_data,
                      volume_lba + reserved, &file_cluster, &file_size);
    sparse = found;
    if (!found)
#endif
    found = find_file("LINUX   BIN", root_cluster, sectors_per_cluster, first_data,
                      volume_lba + reserved, &file_cluster, &file_size);
    if (found) {
        load_address = 0x80000000u;
        max_size = 0x03e00000u;
    } else
#endif
    found = find_file("BOOT    BIN", root_cluster, sectors_per_cluster, first_data,
                      volume_lba + reserved, &file_cluster, &file_size);
    if (!found || file_cluster < 2 || !file_size || file_size > max_size) fail(6);

#ifdef LINUX_BOOT
#ifdef SPARSE_LINUX_BOOT
    const char *filename = sparse ? "LINUXSP.BIN" :
                           (load_address == 0x80000000u ? "LINUX.BIN" : "BOOT.BIN");
#else
    const char *filename = load_address == 0x80000000u ? "LINUX.BIN" : "BOOT.BIN";
#endif
#ifndef SPARSE_LINUX_BOOT
    u32 displayed = 0;
#endif
#ifdef SPARSE_LINUX_BOOT
    u32 displayed = 0;
    if (!sparse)
#endif
    progress(filename, displayed);
#endif
#ifdef SPARSE_LINUX_BOOT
    if (sparse) {
        struct sparse_stream stream = {
            file_cluster, 0, sectors_per_cluster, first_data, volume_lba + reserved
        };
        if (!sparse_image_load(&stream, sparse_next_sector, SECTOR, file_size,
                               (volatile u8 *)load_address, max_size, sparse_progress))
            fail(7);
        progress(filename, 20);
    } else {
#endif
    u32 loaded = 0;
    volatile u8 *destination = (volatile u8 *)load_address;
    cluster = file_cluster;
    while (loaded < file_size && cluster >= 2 && cluster < 0x0ffffff8u) {
        u32 cluster_lba = first_data + multiply(cluster - 2, sectors_per_cluster);
        for (u32 sector = 0; sector != sectors_per_cluster && loaded < file_size; ++sector) {
            read_sector(cluster_lba + sector);
            for (u32 byte = 0; byte != 512 && loaded < file_size; ++byte)
                destination[loaded++] = SECTOR[byte];
#ifdef LINUX_BOOT
            u32 filled = (loaded * 20u) / file_size;
            if (filled > displayed) {
                displayed = filled;
                progress(filename, displayed);
            }
#endif
        }
        if (loaded < file_size) cluster = next_cluster(cluster, volume_lba + reserved);
    }
    if (loaded != file_size) fail(2);
#ifdef SPARSE_LINUX_BOOT
    }
#endif
    GPIO = 0;
#ifdef LINUX_BOOT
    uart_text(load_address == 0x80000000u ?
              "\r\nLoading complete; starting OpenSBI...\r\n" :
              "\r\nLoading complete; starting BOOT.BIN...\r\n");
    uart_wait();
#endif
    __asm__ volatile ("fence.i" ::: "memory");
#ifdef LINUX_BOOT
    if (load_address == 0x80000000u) {
        __asm__ volatile ("li a0, 0\n\tli a1, 0\n\tjr %0" :: "r"(load_address) : "a0", "a1", "memory");
        __builtin_unreachable();
    }
#endif
    ((void (*)(void))load_address)();
    fail(1);
}