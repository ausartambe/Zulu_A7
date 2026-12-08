typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define GPIO       (*(volatile u32 *)0xf0000000u)
#define CHANNELS   (*(volatile u32 *)0xf0000004u)
#define CHANNEL_OE (*(volatile u32 *)0xf0000008u)
#define PMOD_DATA  (*(volatile u32 *)0xf0000010u)
#define PMOD_OE    (*(volatile u32 *)0xf0000014u)
#define TIMER_MS   (*(volatile u32 *)0xf0000020u)
#define SPI_CS     (*(volatile u8  *)0xf0000100u)
#define SPI_DATA   (*(volatile u8  *)0xf0000104u)
#define SPI_STATUS (*(volatile u32 *)0xf0000108u)
#define SECTOR     ((volatile u8 *)0x00013000u)

static u16 le16(volatile u8 *p) { return (u16)p[0] | ((u16)p[1] << 8); }
static u32 le32(volatile u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }

static void delay_ms(u32 delay) {
    u32 start = TIMER_MS;
    while ((u32)(TIMER_MS - start) < delay) { }
}

static void lcd_nibble(u8 nibble, u8 data) {
    PMOD_DATA = nibble & 15u;
    CHANNELS = data ? 1u : 0u;
    delay_ms(2);
    CHANNELS = (data ? 1u : 0u) | 2u;
    delay_ms(2);
    CHANNELS = data ? 1u : 0u;
    delay_ms(2);
}

static void lcd_byte(u8 value, u8 data) {
    lcd_nibble(value >> 4, data);
    lcd_nibble(value, data);
}

static void lcd_init(void) {
    PMOD_DATA = 0;
    CHANNELS = 0;
    PMOD_OE = 15u;
    CHANNEL_OE = 3u;
    delay_ms(80);
    lcd_nibble(3, 0);
    delay_ms(6);
    lcd_nibble(3, 0);
    delay_ms(2);
    lcd_nibble(3, 0);
    delay_ms(2);
    lcd_nibble(2, 0);
    lcd_byte(0x28, 0);
    lcd_byte(0x08, 0);
    lcd_byte(0x01, 0);
    delay_ms(4);
    lcd_byte(0x06, 0);
    lcd_byte(0x0c, 0);
}

static void fail(u32 color) {
    static const char message[] = "SD ERROR ";
    GPIO = color;
    lcd_byte(0x01, 0);
    delay_ms(4);
    for (u32 i = 0; message[i]; ++i) lcd_byte((u8)message[i], 1);
    lcd_byte((u8)('0' + color), 1);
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

void boot_main(void) {
    u32 volume_lba = 0, reserved, fats, fat_sectors, first_data, root_cluster, sectors_per_cluster;
    u32 cluster, file_cluster = 0, file_size = 0;
    lcd_init();
    sd_init();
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

    cluster = root_cluster;
    while (cluster < 0x0ffffff8u && !file_cluster) {
        u32 cluster_lba = first_data + multiply(cluster - 2, sectors_per_cluster);
        for (u32 sector = 0; sector != sectors_per_cluster && !file_cluster; ++sector) {
            read_sector(cluster_lba + sector);
            for (u32 entry = 0; entry != 512; entry += 32) {
                volatile u8 *directory = SECTOR + entry;
                if (directory[0] == 0) break;
                if (directory[0] == 0xe5 || (directory[11] & 0x18u)) continue;
                if (directory[0] == 'H' && directory[1] == 'E' && directory[2] == 'L' &&
                    directory[3] == 'L' && directory[4] == 'O' && directory[5] == ' ' &&
                    directory[6] == ' ' && directory[7] == ' ' && directory[8] == 'T' &&
                    directory[9] == 'X' && directory[10] == 'T') {
                    file_cluster = ((u32)le16(directory + 20) << 16) | le16(directory + 26);
                    file_size = le32(directory + 28);
                    break;
                }
            }
        }
        if (!file_cluster) cluster = next_cluster(cluster, volume_lba + reserved);
    }
    if (file_cluster < 2 || file_cluster >= 0x0ffffff8u ||
        !file_size || file_size > 512u) fail(6);
    read_sector(first_data + multiply(file_cluster - 2, sectors_per_cluster));
    u32 shown = 0;
    for (u32 i = 0; i < file_size && shown < 16; ++i) {
        u8 ch = SECTOR[i];
        if (ch == '\r' || ch == '\n') break;
        if (ch < 0x20u || ch > 0x7eu) fail(7);
        lcd_byte(ch, 1);
        ++shown;
    }
    if (!shown) fail(7);
    GPIO = 0;
    for (;;) { }
}