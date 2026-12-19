import glob
import re
from random import shuffle
from dataclasses import dataclass
from email.utils import parseaddr
from clerk.model import Document, DocumentMeta, Person, ReEmail



class CorporateBenchParser:
    def __init__(self):
        pass

    def read_data(self, data_path):
        with open(data_path, 'r') as fp:
            text = fp.read()
            source_type, source_name = self.get_source(data_path)
        return text, source_type, source_name

    def get_source(self, data_path):
        data_path = data_path.split('/')[-1]
        return data_path.split('_')[0], data_path.replace('.txt', '')

    def parse(self, data_path: str):
        raw_text, source_type, source_name = self.read_data(data_path)
        title = data_path.split('/')[-1]
        if source_type == "calendar":
            return self.parse_calendar(raw_text, title)
        else:
            return self.parse_email(raw_text, title, source=source_type)

    def parse_person(self, text):
        match = re.match(r'(.+?)\s*[\(<](.+?)[\)>]$', text.strip())

        if match:
            return Person(
                name=match.group(1).strip(),
                email=match.group(2).strip()
            )

        name, email = parseaddr(text)
        return Person(name=name, email=email)


    def parse_calendar(self, raw_text, title):
        meta = {'To': [], 'Attendees': []}
        section = None

        for line in raw_text.strip().splitlines():
            line = line.strip()

            if line == 'Attendees:':
                section = 'Attendees'

            elif line.startswith(('Subject:', 'From:', 'To:', 'Date:', 'Organizer:')):
                key, value = line.split(':', 1)
                key, value = key.strip(), value.strip()

                if key in ('From', 'Organizer'):
                    meta[key] = self.parse_person(value)

                elif key == 'To':
                    meta[key] = [self.parse_person(p) for p in value.split(',')]

                else:
                    meta[key] = value

            elif section == 'Attendees' and line.startswith('-'):
                meta['Attendees'].append(self.parse_person(line.lstrip('- ').strip()))
        
        meta['source_type'] = 'calendar'
        meta['file_name'] = title
        document_object = Document(raw_text=raw_text, meta=DocumentMeta(**meta))
        return document_object

    def parse_re(self, text):
        re_email_obj = None
        pattern = r"On\s+(\d{4}-\d{2}-\d{2}),\s+(.+?)\s+wrote:"
        match = re.search(pattern, text)
        if match:
            date = match.group(1)
            sender = match.group(2)
            re_email = text[match.end():]
            without_re_email = text[:match.start()]
            re_email = re_email.replace('\n>', '\n')
            if re_email.startswith('\n'):
                re_email = re_email[1:]
            re_email = re_email.strip()
            re_email_obj = ReEmail(date=date, sender=sender, body=re_email)
        else:
            without_re_email = text
        return without_re_email, re_email_obj

    def parse_signature(self, meta, body):
        sender = meta.from_person.name

        # Find the last line containing the sender's full name
        last_idx = next(
            i for i in range(len(body) - 1, -1, -1)
            if sender in body[i]
        )

        # Split starting from the previous line
        split_idx = max(0, last_idx - 1)


        signature = '\n'.join(body[split_idx:])
        body = '\n'.join(body[:split_idx])
        
        return body, signature


    def parse_email(self, raw_text, title, source = "email"):
        if source == "re":
            text, re_email = self.parse_re(raw_text)
        else:
            text = raw_text
            re_email = None
        
        email = text.split('\n')
        meta = '\n'.join(email[:9])
        meta = self.parse_meta(meta, title=title, source=source)
        
        body, signature = self.parse_signature(meta, email[9:])
        
        return Document(raw_text=raw_text, meta=meta, body=body, signature=signature, re=re_email)

    def parse_meta(self, meta, title, source='email'):
        meta_dict = {'To' : []}
        for ix, line in enumerate(meta.split('\n')):
            if ix == 1:
                info = line.split(':')[1]
                name, email = parseaddr(info)
                meta_dict['From'] = Person(name=name, email=email)
            elif ix == 2:
                info = line.split(':')[1]
                for individual in info.split(','):
                    name, email = parseaddr(individual)
                    
                    meta_dict['To'].append(Person(name=name, email=email))
            else:
                if ':' in line:
                    key, value = line.split(':', 1)
                    meta_dict[key.strip()] = value.strip()
        meta_dict['source_type'] = source
        meta_dict['file_name'] = title
        return DocumentMeta(**meta_dict)
